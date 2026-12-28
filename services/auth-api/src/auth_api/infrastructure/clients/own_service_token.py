"""Token de servico da propria Auth API para as rotas internas dos outros servicos.

A Auth API emite os tokens de servico (ADR-031, SPEC-004). Quando ela chama o Servico de
Usuarios, assina o proprio token direto, com a chave dos tokens de servico, em vez de pedi-lo
a si mesma por client credentials (DEC-118 q1, Eduardo Kipper, 2026-12-15; TASK-USER-034).
O token fica guardado ate pouco antes de vencer, como no `ServiceTokenProvider` do
sura-common que os outros servicos usam, e `invalidate` o descarta depois de um 401.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from threading import Lock
from typing import Protocol

from sura_common.service_auth import (
    DEFAULT_REFRESH_MARGIN_SECONDS,
    ServiceTokenUnavailableError,
)

from auth_api.application.service_token_service import IssuedServiceToken


class OwnTokenSigner(Protocol):
    def issue_own(
        self, audience: str, *, correlation_id: str | None = None
    ) -> IssuedServiceToken: ...


class OwnServiceTokenProvider:
    """Token de servico de `autenticacao-e-acessos` para cada destino, assinado sob demanda."""

    def __init__(
        self,
        signer: OwnTokenSigner,
        *,
        clock: Callable[[], float] = time.monotonic,
        refresh_margin_seconds: float = DEFAULT_REFRESH_MARGIN_SECONDS,
    ) -> None:
        self._signer = signer
        self._clock = clock
        self._refresh_margin_seconds = refresh_margin_seconds
        # Destino -> (token, instante de renovar).
        self._tokens: dict[str, tuple[str, float]] = {}
        self._lock = Lock()

    def __repr__(self) -> str:
        # O token nunca aparece em repr.
        return "OwnServiceTokenProvider()"

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        """Token para `audience`, do cache ou assinado agora.

        Levanta `ServiceTokenUnavailableError` quando a assinatura falha, com o tipo da
        falha e sem a mensagem, que poderia trazer detalhe da chave.
        """

        with self._lock:
            cached = self._tokens.get(audience)
            if cached is not None and self._clock() < cached[1]:
                return cached[0]

            # A validade conta do momento da assinatura.
            signed_at = self._clock()
            try:
                issued = self._signer.issue_own(audience, correlation_id=correlation_id)
            except Exception as exc:  # noqa: BLE001
                raise ServiceTokenUnavailableError(error_type=type(exc).__name__) from None

            self._tokens[audience] = (
                issued.token,
                signed_at + issued.expires_in - self._refresh_margin_seconds,
            )

            return issued.token

    def invalidate(self, audience: str) -> None:
        """Descarta o token guardado para `audience`; o proximo `token_for` assina outro."""

        with self._lock:
            self._tokens.pop(audience, None)
