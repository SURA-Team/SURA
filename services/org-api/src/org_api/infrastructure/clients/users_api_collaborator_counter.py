"""Contagem de colaboradores pelo `countPropertyUserLinks` do Servico de Usuarios (ADR-016).

Ate 100 propriedades por chamada, com timeout, retentativa, circuit breaker (HLD 5.4) e um
cache de vida curta em memoria sobre as contagens. Repassa o token do usuario enquanto a
autenticacao entre servicos esta PENDENTE.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from threading import Lock
from typing import Any

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
)
from org_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from org_api.infrastructure.clients.dependency_failure_log import (
    CIRCUIT_OPEN,
    HTTP_STATUS,
    INVALID_RESPONSE,
    NETWORK_ERROR,
    DependencyFailureLog,
)

LINK_COUNTS_PATH = "users/link-counts"
MAX_PROPERTY_IDS_PER_CALL = 100


class UsersApiLinkCountClient:
    """Cliente HTTP sincrono de `countPropertyUserLinks`, compartilhado pelo servico.

    O circuit breaker e unico para todas as requisicoes: depois das falhas seguidas, o
    Servico de Usuarios deixa de ser chamado ate o fim do intervalo de reabertura.

    O cache guarda a contagem de cada propriedade por `cache_ttl_seconds` e fica so na
    memoria do processo: nada e gravado no banco de Estrutura Organizacional (ADR-001 e
    ADR-016). Com 0, o cache esta desligado. So respostas bem-sucedidas entram no cache, e
    uma falha nunca guarda valor nenhum. O prazo de 60 segundos foi decisao do responsavel pela
    TASK-ORG-005 em 2026-10-15. Com `use_cache=False`, a leitura pula o cache e a resposta
    nova o atualiza.
    """

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        failure_log: DependencyFailureLog | None = None,
        cache_ttl_seconds: float = 0.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._failure_log = failure_log or DependencyFailureLog("users-api")
        self._cache_ttl_seconds = cache_ttl_seconds
        self._clock = clock
        self._cache: dict[str, tuple[int, float]] = {}
        self._cache_lock = Lock()

    def for_request(
        self,
        access_token: str,
        correlation_id: str | None,
    ) -> UsersApiCollaboratorCounter:
        """Contador ligado ao token e a correlacao da requisicao em andamento."""

        return UsersApiCollaboratorCounter(self, access_token, correlation_id)

    def count(
        self,
        property_ids: Sequence[str],
        access_token: str,
        correlation_id: str | None,
        use_cache: bool = True,
    ) -> dict[str, int]:
        unique_ids = list(dict.fromkeys(property_ids))
        counts = self._cached_counts(unique_ids) if use_cache else {}
        missing = [property_id for property_id in unique_ids if property_id not in counts]
        fetched: dict[str, int] = {}

        for start in range(0, len(missing), MAX_PROPERTY_IDS_PER_CALL):
            chunk = missing[start : start + MAX_PROPERTY_IDS_PER_CALL]
            fetched.update(self._count_chunk(chunk, access_token, correlation_id))

        self._store(fetched)
        counts.update(fetched)

        return {property_id: counts[property_id] for property_id in unique_ids}

    def _cached_counts(self, property_ids: list[str]) -> dict[str, int]:
        """Contagens ainda validas no cache; as vencidas saem dele."""

        if self._cache_ttl_seconds <= 0:
            return {}

        now = self._clock()
        found: dict[str, int] = {}

        with self._cache_lock:
            for property_id in property_ids:
                entry = self._cache.get(property_id)
                if entry is None:
                    continue
                count, expires_at = entry
                if now < expires_at:
                    found[property_id] = count
                else:
                    del self._cache[property_id]

        return found

    def _store(self, counts: Mapping[str, int]) -> None:
        if self._cache_ttl_seconds <= 0 or not counts:
            return

        expires_at = self._clock() + self._cache_ttl_seconds

        with self._cache_lock:
            for property_id, count in counts.items():
                self._cache[property_id] = (count, expires_at)

    def _count_chunk(
        self,
        property_ids: list[str],
        access_token: str,
        correlation_id: str | None,
    ) -> dict[str, int]:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise CollaboratorCountUnavailableError from exc

        response = self._get_with_retry(property_ids, access_token, correlation_id)

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # O servico respondeu, mas recusou a consulta (token, permissao ou
                # parametro): a contagem nao sai, sem contar falha de disponibilidade.
                self._circuit_breaker.record_success()
            self._failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            raise CollaboratorCountUnavailableError

        try:
            counts = _parse_counts(response.json(), property_ids)
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise CollaboratorCountUnavailableError from exc

        self._circuit_breaker.record_success()

        return counts

    def _get_with_retry(
        self,
        property_ids: list[str],
        access_token: str,
        correlation_id: str | None,
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {access_token}"}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        params = [("propertyId", property_id) for property_id in property_ids]

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(LINK_COUNTS_PATH, params=params, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise CollaboratorCountUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


class UsersApiCollaboratorCounter:
    """Implementa o port CollaboratorCounter para uma requisicao."""

    def __init__(
        self,
        client: UsersApiLinkCountClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def count_active_collaborators(
        self, property_ids: Sequence[str], use_cache: bool = True
    ) -> Mapping[str, int]:
        if not property_ids:
            return {}

        return self._client.count(
            property_ids, self._access_token, self._correlation_id, use_cache=use_cache
        )


def _parse_counts(body: Any, property_ids: list[str]) -> dict[str, int]:
    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    counts: dict[str, int] = {}
    for item in items:
        property_id = item["propertyId"]
        count = item["collaboratorsCount"]
        if not isinstance(property_id, str) or isinstance(count, bool):
            raise TypeError("Contagem em formato invalido.")
        if not isinstance(count, int) or count < 0:
            raise TypeError("Contagem em formato invalido.")
        counts[property_id] = count

    missing = [property_id for property_id in property_ids if property_id not in counts]
    if missing:
        raise KeyError("A resposta nao trouxe todas as propriedades pedidas.")

    return {property_id: counts[property_id] for property_id in property_ids}
