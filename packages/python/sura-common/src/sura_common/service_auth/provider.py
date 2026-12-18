"""Pedido, cache e renovacao do token de servico pelo servico chamador (ADR-031).

O servico chamador troca o proprio identificador e o segredo por um token de servico em
`issueServiceToken` (`POST /auth/service-tokens` do contrato de Autenticacao e Acessos),
um para cada servico de destino (`audience`). O token vale `expiresIn` segundos e fica
em cache ate pouco antes de vencer, para que cada chamada interna nao vire tambem uma
chamada a Auth API.

A chamada HTTP fica com o servico, como a leitura do JWK Set no verificador: aqui ficam
o corpo do pedido, a leitura da resposta e o cache. O segredo nunca entra em log, em
mensagem de erro nem no `repr`.

Cada destino tem a propria trava: o pedido de um token nao atrasa a leitura do cache nem
o pedido de outro destino. Depois de uma falha, o destino espera
`failure_backoff_seconds` antes de pedir de novo, e as chamadas desse intervalo falham na
hora, com o mesmo motivo, em vez de esperar o timeout da Auth API uma atras da outra.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from threading import Lock
from typing import Any

# Relativo: a URL-base da Auth API ja termina em `/api/v1` (ADR-012).
SERVICE_TOKEN_PATH = "auth/service-tokens"
# O token e renovado este tempo antes de vencer, para nao chegar vencido ao destino.
DEFAULT_REFRESH_MARGIN_SECONDS = 60.0
# Depois de uma falha, o destino espera este tempo antes de pedir outro token.
DEFAULT_FAILURE_BACKOFF_SECONDS = 5.0

RequestServiceToken = Callable[[Mapping[str, str], str | None], Any]
"""Envia o corpo do pedido a `issueServiceToken`, com a correlacao, e devolve o JSON da
resposta HTTP 200. Qualquer outra resposta, ou a falha de rede, levanta
`ServiceTokenUnavailableError`."""


class ServiceTokenUnavailableError(Exception):
    """A Auth API nao emitiu o token de servico: rede, recusa ou resposta fora do contrato.

    `status_code` traz o status HTTP da Auth API, quando ela respondeu (401
    `AUTH_SERVICE_TOKEN_FAILED` indica segredo errado ou servico fora do cadastro), e
    `error_type`, o tipo da falha de rede ou de leitura. Nenhum dos dois traz o segredo.
    """

    def __init__(self, *, status_code: int | None = None, error_type: str | None = None) -> None:
        super().__init__("Token de servico indisponivel.")
        self.status_code = status_code
        self.error_type = error_type


class ServiceTokenProvider:
    """Devolve um token de servico valido para cada destino, pedindo-o so quando precisa."""

    def __init__(
        self,
        *,
        service_id: str,
        service_secret: str,
        request_token: RequestServiceToken,
        clock: Callable[[], float] = time.monotonic,
        refresh_margin_seconds: float = DEFAULT_REFRESH_MARGIN_SECONDS,
        failure_backoff_seconds: float = DEFAULT_FAILURE_BACKOFF_SECONDS,
    ) -> None:
        if not service_id or not service_secret:
            raise ValueError("O identificador e o segredo do servico sao obrigatorios.")
        if failure_backoff_seconds < 0:
            raise ValueError("A espera depois de falha nao pode ser negativa.")

        self._service_id = service_id
        self._service_secret = service_secret
        self._request_token = request_token
        self._clock = clock
        self._refresh_margin_seconds = refresh_margin_seconds
        self._failure_backoff_seconds = failure_backoff_seconds
        # Destino -> (token, instante de renovar).
        self._tokens: dict[str, tuple[str, float]] = {}
        # Destino -> (fim da espera, status da Auth API, tipo da falha).
        self._failures: dict[str, tuple[float, int | None, str | None]] = {}
        # Protege so os dicionarios; o pedido a Auth API fica sob a trava do destino.
        self._lock = Lock()
        self._audience_locks: dict[str, Lock] = {}

    def __repr__(self) -> str:
        return f"ServiceTokenProvider(service_id={self._service_id!r})"

    @property
    def service_id(self) -> str:
        return self._service_id

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        """Token para `audience`, do cache ou pedido agora a Auth API.

        Levanta `ServiceTokenUnavailableError` quando a Auth API nao emite o token, e
        tambem, sem chamar a Auth API, durante a espera depois de uma falha.
        """

        cached = self._cached(audience)
        if cached is not None:
            return cached

        with self._audience_lock(audience):
            # Outra chamada pode ter renovado o token ou falhado enquanto esta esperava.
            cached = self._cached(audience)
            if cached is not None:
                return cached
            self._raise_if_backing_off(audience)

            # O relogio e lido antes do pedido: a validade conta do momento da emissao.
            requested_at = self._clock()
            try:
                token, expires_in = _parse_issued_token(
                    self._request_token(
                        {
                            "serviceId": self._service_id,
                            "serviceSecret": self._service_secret,
                            "audience": audience,
                        },
                        correlation_id,
                    )
                )
            except ServiceTokenUnavailableError as exc:
                with self._lock:
                    self._failures[audience] = (
                        self._clock() + self._failure_backoff_seconds,
                        exc.status_code,
                        exc.error_type,
                    )
                raise

            margin = min(self._refresh_margin_seconds, expires_in / 2)
            with self._lock:
                self._tokens[audience] = (token, requested_at + expires_in - margin)
                self._failures.pop(audience, None)

            return token

    def invalidate(self, audience: str) -> None:
        """Descarta o token em cache de `audience`, recusado pelo destino (HTTP 401)."""

        with self._lock:
            self._tokens.pop(audience, None)

    def _cached(self, audience: str) -> str | None:
        with self._lock:
            cached = self._tokens.get(audience)
            if cached is not None and self._clock() < cached[1]:
                return cached[0]
            return None

    def _audience_lock(self, audience: str) -> Lock:
        with self._lock:
            return self._audience_locks.setdefault(audience, Lock())

    def _raise_if_backing_off(self, audience: str) -> None:
        with self._lock:
            failure = self._failures.get(audience)
        if failure is not None and self._clock() < failure[0]:
            raise ServiceTokenUnavailableError(status_code=failure[1], error_type=failure[2])


def _parse_issued_token(body: Any) -> tuple[str, float]:
    """Le `data.serviceToken` e `data.expiresIn` da resposta de `issueServiceToken`."""

    try:
        data = body["data"]
        token = data["serviceToken"]
        expires_in = data["expiresIn"]
    except (KeyError, TypeError):
        raise ServiceTokenUnavailableError(error_type="InvalidResponse") from None

    if not isinstance(token, str) or not token:
        raise ServiceTokenUnavailableError(error_type="InvalidResponse")
    if isinstance(expires_in, bool) or not isinstance(expires_in, int) or expires_in <= 0:
        raise ServiceTokenUnavailableError(error_type="InvalidResponse")

    return token, float(expires_in)
