"""Consultas do Servico de Usuarios (ADR-016): `countPropertyUserLinks`, `countSectorUserLinks`,
`listPropertyJobTitles` e `listPropertyUserLinks`.

Ate 100 propriedades (e 100 setores) por chamada, com timeout, retentativa, circuit breaker
(HLD 5.4) e, na contagem por propriedade e nos cargos por propriedade (TASK-ORG-010), um
cache de vida curta em memoria. A contagem por setor (TASK-USER-012) e a da inativacao da
propriedade (SPEC-010) decidem uma escrita e nao usam cache, e os vinculos (TASK-ORG-056) trazem dado pessoal e tambem nao usam. Fora de
`local` e `test`, leva o token de servico do ADR-031 em `Authorization` e o do usuario em
`X-Forwarded-Authorization` (TASK-USER-034).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from threading import Lock
from typing import Any

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.errors import DependencyForbiddenError
from org_api.application.ports.collaborator_aggregates import (
    AggregateOutOfReachError,
    AggregateUnavailableError,
    JobTitleLinkCount,
    JobTitlePreview,
    UserPreview,
)
from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
    PropertyLinkCount,
)
from org_api.application.ports.property_job_titles import (
    PropertyJobTitlesUnavailableError,
)
from org_api.application.ports.property_user_links import (
    PropertyUserLink,
    PropertyUserLinkPage,
    PropertyUserLinksUnavailableError,
)
from org_api.application.ports.sector_link_counter import (
    SectorLinkCount,
    SectorLinkCountUnavailableError,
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
from org_api.infrastructure.clients.service_token import internal_call_headers

LINK_COUNTS_PATH = "users/link-counts"
SECTOR_LINK_COUNTS_PATH = "users/sector-link-counts"
PROPERTY_JOB_TITLES_PATH = "users/property-job-titles"
PROPERTY_USER_LINKS_PATH = "users/links"
JOB_TITLE_LINK_COUNTS_PATH = "users/job-title-link-counts"
JOB_TITLE_PREVIEWS_PATH = "users/job-title-user-previews"
PROPERTY_PREVIEWS_PATH = "users/property-user-previews"
MAX_JOB_TITLE_IDS_PER_CALL = 100
MAX_PROPERTY_IDS_PER_CALL = 100
MAX_SECTOR_IDS_PER_CALL = 100


class UsersApiLinkCountClient:
    """Cliente HTTP sincrono das contagens do Servico de Usuarios, compartilhado pelo servico.

    O circuit breaker e unico para todas as requisicoes, das duas contagens: depois das
    falhas seguidas, o Servico de Usuarios deixa de ser chamado ate o fim do intervalo de
    reabertura.

    O cache guarda a contagem de cada propriedade por `cache_ttl_seconds` e fica so na
    memoria do processo: nada e gravado no banco de Estrutura Organizacional (ADR-001 e
    ADR-016). Com 0, o cache esta desligado. So respostas bem-sucedidas entram no cache, e
    uma falha nunca guarda valor nenhum. O prazo de 60 segundos foi decisao do responsavel pela
    TASK-ORG-005 em 2026-10-15. `count_property_links` pula o cache, e a resposta nova o
    atualiza.
    """

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        failure_log: DependencyFailureLog | None = None,
        cache_ttl_seconds: float = 0.0,
        clock: Callable[[], float] = time.monotonic,
        service_token: Callable[[], str | None] | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._service_token = service_token
        self._max_retries = max_retries
        self._failure_log = failure_log or DependencyFailureLog("users-api")
        self._cache_ttl_seconds = cache_ttl_seconds
        self._clock = clock
        self._cache: dict[str, tuple[int, float]] = {}
        self._job_titles_cache: dict[str, tuple[tuple[str, ...], float]] = {}
        self._cache_lock = Lock()

    def for_request(
        self,
        access_token: str,
        correlation_id: str | None,
    ) -> UsersApiCollaboratorCounter:
        """Contador ligado ao token e a correlacao da requisicao em andamento."""

        return UsersApiCollaboratorCounter(self, access_token, correlation_id)

    def sector_counter_for_request(
        self,
        access_token: str,
        correlation_id: str | None,
    ) -> UsersApiSectorLinkCounter:
        """Contador por setor ligado ao token e a correlacao da requisicao (TASK-USER-012)."""

        return UsersApiSectorLinkCounter(self, access_token, correlation_id)

    def job_titles_for_request(
        self,
        access_token: str,
        correlation_id: str | None,
    ) -> UsersApiPropertyJobTitlesReader:
        """Leitor dos cargos por propriedade ligado ao token e a correlacao (TASK-ORG-010)."""

        return UsersApiPropertyJobTitlesReader(self, access_token, correlation_id)

    def user_links_for_request(
        self,
        access_token: str,
        correlation_id: str | None,
    ) -> UsersApiPropertyUserLinks:
        """Vinculos de colaboradores ligados ao token e a correlacao (TASK-ORG-056)."""

        return UsersApiPropertyUserLinks(self, access_token, correlation_id)

    def aggregates_for_request(
        self,
        access_token: str,
        correlation_id: str | None,
    ) -> UsersApiCollaboratorAggregates:
        """Contagens e previas das telas, ligadas ao token e a correlacao (SPEC-011)."""

        return UsersApiCollaboratorAggregates(self, access_token, correlation_id)

    def count_job_title_links(
        self,
        job_title_ids: Sequence[str],
        access_token: str,
        correlation_id: str | None,
        sector_id: str | None = None,
    ) -> dict[str, JobTitleLinkCount]:
        """Contagem de cada cargo, sem cache, em blocos de ate 100."""

        unique_ids = list(dict.fromkeys(job_title_ids))
        counts: dict[str, JobTitleLinkCount] = {}

        for start in range(0, len(unique_ids), MAX_JOB_TITLE_IDS_PER_CALL):
            chunk = unique_ids[start : start + MAX_JOB_TITLE_IDS_PER_CALL]
            params = [("jobTitleId", job_title_id) for job_title_id in chunk]
            if sector_id is not None:
                params.append(("sectorId", sector_id))
            counts.update(
                self._fetch_aggregate(
                    JOB_TITLE_LINK_COUNTS_PATH,
                    params,
                    lambda body, c=chunk: _parse_job_title_counts(body, c),
                    access_token,
                    correlation_id,
                )
            )

        return counts

    def preview_job_title_users(
        self,
        job_title_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> JobTitlePreview:
        return self._fetch_aggregate(
            JOB_TITLE_PREVIEWS_PATH,
            [("jobTitleId", job_title_id)],
            _parse_job_title_preview,
            access_token,
            correlation_id,
        )

    def preview_property_users(
        self,
        property_ids: Sequence[str],
        access_token: str,
        correlation_id: str | None,
    ) -> dict[str, tuple[UserPreview, ...]]:
        """Previa das propriedades no alcance; as demais ficam fora do resultado."""

        unique_ids = list(dict.fromkeys(property_ids))
        previews: dict[str, tuple[UserPreview, ...]] = {}

        for start in range(0, len(unique_ids), MAX_PROPERTY_IDS_PER_CALL):
            chunk = unique_ids[start : start + MAX_PROPERTY_IDS_PER_CALL]
            previews.update(
                self._fetch_aggregate(
                    PROPERTY_PREVIEWS_PATH,
                    [("propertyId", property_id) for property_id in chunk],
                    _parse_property_previews,
                    access_token,
                    correlation_id,
                )
            )

        return previews

    def _fetch_aggregate[ResultT](
        self,
        path: str,
        params: list[tuple[str, str]],
        parse: Callable[[Any], ResultT],
        access_token: str,
        correlation_id: str | None,
    ) -> ResultT:
        """O 403 `FORBIDDEN` e "fora do alcance"; o resto, inclusive o 404 de um Servico de
        Usuarios ainda sem a rota, e "indisponivel" (SPEC-011, D3 e D8)."""

        try:
            return self.fetch(
                path, params, parse, access_token, correlation_id, AggregateUnavailableError
            )
        except AggregateUnavailableError as exc:
            if isinstance(exc.__cause__, DependencyForbiddenError):
                raise AggregateOutOfReachError from exc
            raise

    def list_property_user_links(
        self,
        property_id: str,
        page: int,
        page_size: int,
        access_token: str,
        correlation_id: str | None,
        sector_id: str | None = None,
        search: str | None = None,
    ) -> PropertyUserLinkPage:
        """Uma pagina de `listPropertyUserLinks`, sem cache: os itens trazem o e-mail.

        `sectorId` e `search` so vao quando informados (SPEC-009, research D5).
        """

        params = [("propertyId", property_id), ("page", str(page)), ("pageSize", str(page_size))]
        if sector_id is not None:
            params.append(("sectorId", sector_id))
        if search is not None:
            params.append(("search", search))

        return self.fetch(
            PROPERTY_USER_LINKS_PATH,
            params,
            _parse_user_links,
            access_token,
            correlation_id,
            PropertyUserLinksUnavailableError,
        )

    def list_property_job_titles(
        self,
        property_ids: Sequence[str],
        access_token: str,
        correlation_id: str | None,
    ) -> dict[str, tuple[str, ...]]:
        """Cargos distintos de cada propriedade, com o mesmo cache da contagem por propriedade.

        O `jobTitlesCount` e so exibido e nao decide escrita, por isso usa o cache, como o
        `collaboratorsCount` (TASK-ORG-005 e TASK-ORG-010).
        """

        unique_ids = list(dict.fromkeys(property_ids))
        found = _valid_entries(
            self._job_titles_cache,
            unique_ids,
            self._cache_ttl_seconds,
            self._clock,
            self._cache_lock,
        )
        missing = [property_id for property_id in unique_ids if property_id not in found]
        fetched: dict[str, tuple[str, ...]] = {}

        for start in range(0, len(missing), MAX_PROPERTY_IDS_PER_CALL):
            chunk = missing[start : start + MAX_PROPERTY_IDS_PER_CALL]
            fetched.update(
                self.fetch(
                    PROPERTY_JOB_TITLES_PATH,
                    [("propertyId", property_id) for property_id in chunk],
                    lambda body, c=chunk: _parse_job_titles(body, c),
                    access_token,
                    correlation_id,
                    PropertyJobTitlesUnavailableError,
                )
            )

        if self._cache_ttl_seconds > 0 and fetched:
            expires_at = self._clock() + self._cache_ttl_seconds
            with self._cache_lock:
                for property_id, job_title_ids in fetched.items():
                    self._job_titles_cache[property_id] = (job_title_ids, expires_at)
        found.update(fetched)

        return {property_id: found[property_id] for property_id in unique_ids}

    def count_sector_links(
        self,
        sector_ids: Sequence[str],
        property_ids: Sequence[str],
        access_token: str,
        correlation_id: str | None,
    ) -> dict[tuple[str, str], SectorLinkCount]:
        """Contagem de cada par (setor, propriedade), sem cache, em blocos de ate 100."""

        unique_sectors = list(dict.fromkeys(sector_ids))
        unique_properties = list(dict.fromkeys(property_ids))
        counts: dict[tuple[str, str], SectorLinkCount] = {}

        for sector_start in range(0, len(unique_sectors), MAX_SECTOR_IDS_PER_CALL):
            sectors = unique_sectors[sector_start : sector_start + MAX_SECTOR_IDS_PER_CALL]
            for property_start in range(0, len(unique_properties), MAX_PROPERTY_IDS_PER_CALL):
                properties = unique_properties[
                    property_start : property_start + MAX_PROPERTY_IDS_PER_CALL
                ]
                params = [("sectorId", sector_id) for sector_id in sectors] + [
                    ("propertyId", property_id) for property_id in properties
                ]
                counts.update(
                    self.fetch(
                        SECTOR_LINK_COUNTS_PATH,
                        params,
                        lambda body, s=sectors, p=properties: _parse_sector_counts(body, s, p),
                        access_token,
                        correlation_id,
                        SectorLinkCountUnavailableError,
                    )
                )

        return counts

    def count(
        self,
        property_ids: Sequence[str],
        access_token: str,
        correlation_id: str | None,
    ) -> dict[str, int]:
        unique_ids = list(dict.fromkeys(property_ids))
        counts = self._cached_counts(unique_ids)
        missing = [property_id for property_id in unique_ids if property_id not in counts]
        fetched: dict[str, int] = {}

        for start in range(0, len(missing), MAX_PROPERTY_IDS_PER_CALL):
            chunk = missing[start : start + MAX_PROPERTY_IDS_PER_CALL]
            fetched.update(self._count_chunk(chunk, access_token, correlation_id))

        self._store(fetched)
        counts.update(fetched)

        return {property_id: counts[property_id] for property_id in unique_ids}

    def count_property_links(
        self,
        property_ids: Sequence[str],
        access_token: str,
        correlation_id: str | None,
    ) -> dict[str, PropertyLinkCount]:
        """Colaboradores e convites pendentes de cada propriedade, sem ler o cache."""

        unique_ids = list(dict.fromkeys(property_ids))
        counts: dict[str, PropertyLinkCount] = {}

        for start in range(0, len(unique_ids), MAX_PROPERTY_IDS_PER_CALL):
            chunk = unique_ids[start : start + MAX_PROPERTY_IDS_PER_CALL]
            counts.update(
                self.fetch(
                    LINK_COUNTS_PATH,
                    [("propertyId", property_id) for property_id in chunk],
                    lambda body, c=chunk: _parse_property_links(body, c),
                    access_token,
                    correlation_id,
                    CollaboratorCountUnavailableError,
                )
            )

        self._store({item: count.collaborators_count for item, count in counts.items()})

        return counts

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
        return self.fetch(
            LINK_COUNTS_PATH,
            [("propertyId", property_id) for property_id in property_ids],
            lambda body: _parse_counts(body, property_ids),
            access_token,
            correlation_id,
            CollaboratorCountUnavailableError,
        )

    def fetch[ResultT](
        self,
        path: str,
        params: list[tuple[str, str]],
        parse: Callable[[Any], ResultT],
        access_token: str,
        correlation_id: str | None,
        unavailable: type[Exception],
    ) -> ResultT:
        """Uma consulta com circuit breaker e retentativa; qualquer falha vira `unavailable`."""

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise unavailable from exc

        response = self._get_with_retry(path, params, access_token, correlation_id, unavailable)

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
            required_permission = _forbidden_permission(response)
            if required_permission is not None:
                # As operacoes que dependem da consulta respondem 403, e nao 503 (D6).
                raise unavailable from DependencyForbiddenError(required_permission)
            raise unavailable

        try:
            result = parse(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise unavailable from exc

        self._circuit_breaker.record_success()

        return result

    def _get_with_retry(
        self,
        path: str,
        params: list[tuple[str, str]],
        access_token: str,
        correlation_id: str | None,
        unavailable: type[Exception],
    ) -> httpx.Response:
        headers = internal_call_headers(access_token, self._service_token)
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, params=params, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise unavailable from exc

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

    def count_active_collaborators(self, property_ids: Sequence[str]) -> Mapping[str, int]:
        if not property_ids:
            return {}

        return self._client.count(property_ids, self._access_token, self._correlation_id)

    def count_property_links(
        self, property_ids: Sequence[str]
    ) -> Mapping[str, PropertyLinkCount]:
        if not property_ids:
            return {}

        return self._client.count_property_links(
            property_ids, self._access_token, self._correlation_id
        )


class UsersApiCollaboratorAggregates:
    """Implementa o port CollaboratorAggregates para uma requisicao (SPEC-011)."""

    def __init__(
        self,
        client: UsersApiLinkCountClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def count_by_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> Mapping[str, JobTitleLinkCount]:
        if not job_title_ids:
            return {}

        return self._client.count_job_title_links(
            job_title_ids, self._access_token, self._correlation_id, sector_id=sector_id
        )

    def preview_job_title(self, job_title_id: str) -> JobTitlePreview:
        return self._client.preview_job_title_users(
            job_title_id, self._access_token, self._correlation_id
        )

    def preview_properties(
        self, property_ids: Sequence[str]
    ) -> Mapping[str, tuple[UserPreview, ...]]:
        if not property_ids:
            return {}

        return self._client.preview_property_users(
            property_ids, self._access_token, self._correlation_id
        )


class UsersApiPropertyJobTitlesReader:
    """Implementa o port PropertyJobTitlesReader para uma requisicao (TASK-ORG-010)."""

    def __init__(
        self,
        client: UsersApiLinkCountClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def job_title_ids_by_property(
        self, property_ids: Sequence[str]
    ) -> Mapping[str, tuple[str, ...]]:
        if not property_ids:
            return {}

        return self._client.list_property_job_titles(
            property_ids, self._access_token, self._correlation_id
        )


class UsersApiPropertyUserLinks:
    """Implementa o port PropertyUserLinks para uma requisicao (TASK-ORG-056)."""

    def __init__(
        self,
        client: UsersApiLinkCountClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def list_links(
        self,
        property_id: str,
        page: int,
        page_size: int,
        sector_id: str | None = None,
        search: str | None = None,
    ) -> PropertyUserLinkPage:
        return self._client.list_property_user_links(
            property_id,
            page,
            page_size,
            self._access_token,
            self._correlation_id,
            sector_id=sector_id,
            search=search,
        )


class UsersApiSectorLinkCounter:
    """Implementa o port SectorLinkCounter para uma requisicao (TASK-USER-012)."""

    def __init__(
        self,
        client: UsersApiLinkCountClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def count(
        self,
        sector_ids: Sequence[str],
        property_ids: Sequence[str],
    ) -> Mapping[tuple[str, str], SectorLinkCount]:
        if not sector_ids or not property_ids:
            return {}

        return self._client.count_sector_links(
            sector_ids, property_ids, self._access_token, self._correlation_id
        )


def _forbidden_permission(response: httpx.Response) -> str | None:
    """A permissao exigida de um 403 `FORBIDDEN` do Servico de Usuarios (ADR-019)."""

    if response.status_code != httpx.codes.FORBIDDEN:
        return None
    try:
        error = response.json()["error"]
        required = error["details"]["requiredPermission"]
    except (ValueError, KeyError, TypeError):
        return None
    if error.get("code") != "FORBIDDEN" or not isinstance(required, str) or not required:
        return None

    return required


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


def _parse_property_links(body: Any, property_ids: list[str]) -> dict[str, PropertyLinkCount]:
    collaborators = _parse_counts(body, property_ids)
    pending = {
        item["propertyId"]: _non_negative_int(item["pendingInvitationsCount"])
        for item in body["data"]["items"]
    }

    return {
        property_id: PropertyLinkCount(count, pending[property_id])
        for property_id, count in collaborators.items()
    }


def _parse_sector_counts(
    body: Any,
    sector_ids: list[str],
    property_ids: list[str],
) -> dict[tuple[str, str], SectorLinkCount]:
    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    counts: dict[tuple[str, str], SectorLinkCount] = {}
    for item in items:
        sector_id = item["sectorId"]
        property_id = item["propertyId"]
        if not isinstance(sector_id, str) or not isinstance(property_id, str):
            raise TypeError("Contagem em formato invalido.")
        counts[(sector_id, property_id)] = SectorLinkCount(
            linked_users_count=_non_negative_int(item["linkedUsersCount"]),
            pending_invitations_count=_non_negative_int(item["pendingInvitationsCount"]),
        )

    wanted = [(sector_id, property_id) for sector_id in sector_ids for property_id in property_ids]
    if any(pair not in counts for pair in wanted):
        raise KeyError("A resposta nao trouxe todos os pares de setor e propriedade pedidos.")

    return {pair: counts[pair] for pair in wanted}


def _parse_job_title_counts(body: Any, job_title_ids: list[str]) -> dict[str, JobTitleLinkCount]:
    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    counts = {
        _text(item["jobTitleId"]): JobTitleLinkCount(
            linked_users_count=_non_negative_int(item["linkedUsersCount"]),
            properties_count=_non_negative_int(item["propertiesCount"]),
        )
        for item in items
    }
    if any(job_title_id not in counts for job_title_id in job_title_ids):
        raise KeyError("A resposta nao trouxe todos os cargos pedidos.")

    return {job_title_id: counts[job_title_id] for job_title_id in job_title_ids}


def _parse_job_title_preview(body: Any) -> JobTitlePreview:
    data = body["data"]
    total = data.get("totalCount")

    return JobTitlePreview(
        items=tuple(
            UserPreview(_text(item["id"]), _text(item["name"]), _text(item["propertyId"]))
            for item in data["items"]
        ),
        total_count=None if total is None else _non_negative_int(total),
    )


def _parse_property_previews(body: Any) -> dict[str, tuple[UserPreview, ...]]:
    return {
        _text(item["propertyId"]): tuple(
            UserPreview(_text(user["id"]), _text(user["name"])) for user in item["users"]
        )
        for item in body["data"]["items"]
    }


def _text(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise TypeError("Texto em formato invalido.")

    return value


def _non_negative_int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise TypeError("Contagem em formato invalido.")

    return value


def _parse_job_titles(body: Any, property_ids: list[str]) -> dict[str, tuple[str, ...]]:
    items = body["data"]["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    job_titles: dict[str, tuple[str, ...]] = {}
    for item in items:
        property_id = item["propertyId"]
        ids = item["jobTitleIds"]
        if not isinstance(property_id, str) or not isinstance(ids, list):
            raise TypeError("Cargos em formato invalido.")
        if not all(isinstance(job_title_id, str) for job_title_id in ids):
            raise TypeError("Cargos em formato invalido.")
        job_titles[property_id] = tuple(dict.fromkeys(ids))

    if any(property_id not in job_titles for property_id in property_ids):
        raise KeyError("A resposta nao trouxe todas as propriedades pedidas.")

    return {property_id: job_titles[property_id] for property_id in property_ids}


def _parse_user_links(body: Any) -> PropertyUserLinkPage:
    data = body["data"]
    items = data["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")

    links: list[PropertyUserLink] = []
    for item in items:
        name = item.get("name")
        fields = (item["id"], item["email"], item["sectorId"], item["jobTitleId"])
        if not all(isinstance(value, str) for value in fields):
            raise TypeError("Vinculo em formato invalido.")
        if name is not None and not isinstance(name, str):
            raise TypeError("Vinculo em formato invalido.")
        links.append(
            PropertyUserLink(
                user_id=item["id"],
                email=item["email"],
                sector_id=item["sectorId"],
                job_title_id=item["jobTitleId"],
                name=name,
            )
        )

    pagination = data["pagination"]

    return PropertyUserLinkPage(
        items=tuple(links),
        page=_non_negative_int(pagination["page"]),
        page_size=_non_negative_int(pagination["pageSize"]),
        total_items=_non_negative_int(pagination["totalItems"]),
        total_pages=_non_negative_int(pagination["totalPages"]),
    )


def _valid_entries[ValueT](
    cache: dict[str, tuple[ValueT, float]],
    keys: list[str],
    ttl_seconds: float,
    clock: Callable[[], float],
    lock: Lock,
) -> dict[str, ValueT]:
    """Entradas ainda validas no cache; as vencidas saem dele. Com TTL 0, nada."""

    if ttl_seconds <= 0:
        return {}

    now = clock()
    found: dict[str, ValueT] = {}
    with lock:
        for key in keys:
            entry = cache.get(key)
            if entry is None:
                continue
            value, expires_at = entry
            if now < expires_at:
                found[key] = value
            else:
                del cache[key]

    return found
