"""Validacao do vinculo oficial em Estrutura Organizacional (TASK-USER-005).

Quatro consultas, na ordem: `getProperty` (situacao, tipo e nome), `getPropertyTypeSectors`
(o setor e do tipo da propriedade, ADR-017), `getSector` (setor ativo) e
`getSectorJobTitles` (cargo ativo do setor). Os setores do tipo sao usados no lugar da
`presence` do setor porque o contrato da `PropertyType` (`hotel`) e o da `SectorPresence`
(`hotels`) divergem (decisao de 2026-10-20).

A lista, o reenvio e o cancelamento so buscam os nomes do vinculo ja guardado (`names`).

Timeout, retentativa so de leitura e circuit breaker (HLD 5.4). Repassa o Bearer de quem
chama, porque a autenticacao entre servicos esta PENDENTE. 401 ou 403 de Estrutura e
recusa de quem chama, e nao indisponibilidade: o 401 continua 401, porque pede renovacao, e o
403 continua 403 (ADR-019, TASK-AUTH-028).
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any
from urllib.parse import quote

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.errors import InvalidFieldError
from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.application.ports.permission_resolver import AccessTokenRejectedError
from users_api.domain.invitation import LinkNames, NamedRef, OfficialLinkNames
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)

PROPERTIES_READ = "structures.properties.read"
SECTORS_READ = "structures.sectors.read"
JOB_TITLES_READ = "structures.jobTitles.read"
ACTIVE = "active"
INACTIVE_PROPERTY = "inactive"
REJECTED_STATUSES = frozenset({httpx.codes.UNAUTHORIZED, httpx.codes.FORBIDDEN})

logger = _json_stdout_logger(DEPENDENCY_LOGGER_NAME)


class OrgApiStructureDirectory:
    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        env: str = "local",
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._env = env

    def resolve_link(
        self,
        property_id: str,
        sector_id: str,
        job_title_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> OfficialLinkNames:
        call = _Call(self, access_token, correlation_id)

        # So a propriedade inativa e recusada; em implantacao aceita (decisao de 2026-10-20).
        prop = call.get(f"properties/{quote(property_id, safe='')}", PROPERTIES_READ, "PROPERTY_NOT_FOUND")
        if prop is None or prop.get("status") == INACTIVE_PROPERTY:
            raise InvalidFieldError("propertyId")

        type_sectors = call.get(
            f"property-types/{quote(_text(prop, 'type'), safe='')}/sectors", SECTORS_READ, None
        )
        sector_ref = _find(type_sectors, "sectors", sector_id) if type_sectors else None
        if sector_ref is None:
            raise InvalidFieldError("sectorId")

        sector = call.get(f"sectors/{quote(sector_id, safe='')}", SECTORS_READ, "SECTOR_NOT_FOUND")
        if sector is None or sector.get("status") != ACTIVE:
            raise InvalidFieldError("sectorId")

        sector_job_titles = call.get(
            f"sectors/{quote(sector_id, safe='')}/job-titles", SECTORS_READ, "SECTOR_NOT_FOUND"
        )
        job_title = _find(sector_job_titles, "jobTitles", job_title_id) if sector_job_titles else None
        if job_title is None or job_title.get("status") != ACTIVE:
            raise InvalidFieldError("jobTitleId")

        return OfficialLinkNames(
            property=NamedRef(property_id, _text(prop, "name")),
            sector=NamedRef(sector_id, _text(sector, "name")),
            job_title=NamedRef(job_title_id, _text(job_title, "name")),
        )

    def names(
        self,
        property_ids: Iterable[str],
        sector_ids: Iterable[str],
        job_title_ids: Iterable[str],
        access_token: str,
        correlation_id: str | None,
    ) -> LinkNames:
        """`getProperty`, `getSector` e `getJobTitle`, uma vez por identificador distinto.

        So os nomes, sem validar a situacao: um convite continua aparecendo depois que a
        propriedade, o setor ou o cargo e inativado. Um 404 aqui e dado inconsistente, e
        nao campo recusado, e vira indisponibilidade. Do `getProperty` vem tambem o
        responsavel principal da propriedade, sem outra consulta (TASK-USER-006, SPEC-013).
        """

        call = _Call(self, access_token, correlation_id)

        def fetch(kind: str, ids: Iterable[str], permission: str) -> dict[str, dict[str, Any]]:
            return {
                item_id: call.get(f"{kind}/{quote(item_id, safe='')}", permission, None) or {}
                for item_id in dict.fromkeys(ids)
            }

        def names_of(items: dict[str, dict[str, Any]]) -> dict[str, str]:
            return {item_id: _text(data, "name") for item_id, data in items.items()}

        properties = fetch("properties", property_ids, PROPERTIES_READ)

        return LinkNames(
            properties=names_of(properties),
            sectors=names_of(fetch("sectors", sector_ids, SECTORS_READ)),
            job_titles=names_of(fetch("job-titles", job_title_ids, JOB_TITLES_READ)),
            managers={
                item_id: manager
                for item_id, data in properties.items()
                if (manager := _manager(data)) is not None
            },
        )

    def get_data(
        self,
        path: str,
        permission: str,
        not_found_code: str | None,
        access_token: str,
        correlation_id: str | None,
    ) -> dict[str, Any] | None:
        """`data` da resposta; None quando Estrutura responde o `not_found_code`."""

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._log_failure("circuit_open", correlation_id)
            raise StructureUnavailableError from exc

        response = self._get_with_retry(path, access_token, correlation_id)

        if response.status_code in REJECTED_STATUSES:
            self._circuit_breaker.record_success()
            self._log_failure("http_rejected", correlation_id, statusCode=response.status_code)
            if response.status_code == httpx.codes.UNAUTHORIZED:
                raise AccessTokenRejectedError
            raise StructureReadDeniedError(permission)

        if (
            not_found_code is not None
            and response.status_code == httpx.codes.NOT_FOUND
            and _error_code(response) == not_found_code
        ):
            self._circuit_breaker.record_success()
            return None

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                self._circuit_breaker.record_success()
            self._log_failure("http_status", correlation_id, statusCode=response.status_code)
            raise StructureUnavailableError

        try:
            data = response.json()["data"]
            if not isinstance(data, dict):
                raise TypeError("data deve ser um objeto.")
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._log_failure("invalid_response", correlation_id, errorType=type(exc).__name__)
            raise StructureUnavailableError from exc

        self._circuit_breaker.record_success()

        return data

    def _get_with_retry(
        self, path: str, access_token: str, correlation_id: str | None
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {access_token}"}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, headers=headers)
            except httpx.HTTPError as exc:
                if isinstance(exc, httpx.TransportError) and attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._log_failure("network_error", correlation_id, errorType=type(exc).__name__)
                raise StructureUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover

    def _log_failure(self, reason: str, correlation_id: str | None, **fields: Any) -> None:
        """Log JSON em camelCase (ADR-010), sem o token."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na chamada a dependencia",
            eventType="dependency_failure",
            dependency="org-api",
            reason=reason,
            correlationId=correlation_id,
            **fields,
        )
        logger.warning(json.dumps(record, ensure_ascii=False))


class _Call:
    """As consultas de uma validacao, com o mesmo token e a mesma correlacao."""

    def __init__(
        self, directory: OrgApiStructureDirectory, access_token: str, correlation_id: str | None
    ) -> None:
        self._directory = directory
        self._access_token = access_token
        self._correlation_id = correlation_id

    def get(self, path: str, permission: str, not_found_code: str | None) -> dict[str, Any] | None:
        return self._directory.get_data(
            path, permission, not_found_code, self._access_token, self._correlation_id
        )


def _find(data: dict[str, Any], key: str, item_id: str) -> dict[str, Any] | None:
    items = data.get(key)
    if not isinstance(items, list):
        raise StructureUnavailableError

    return next(
        (item for item in items if isinstance(item, dict) and item.get("id") == item_id),
        None,
    )


def _text(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value:
        raise StructureUnavailableError

    return value


def _manager(prop: dict[str, Any]) -> NamedRef | None:
    """Gestor derivado (RN-ORG-118): o responsavel principal da propriedade.

    Le o item de `managers` com `primary` verdadeiro (SPEC-013, pesquisa D4, ADR-040). Sem
    a lista, sem principal ou com o principal sem nome, usa `managerId` e `managerName`,
    obsoletos, que o org-api ainda devolve com o principal. Sem nenhum dos dois completo,
    nao ha gestor.
    """

    managers = prop.get("managers")
    if isinstance(managers, list):
        primary = next(
            (item for item in managers if isinstance(item, dict) and item.get("primary") is True),
            None,
        )
        if primary is not None and (found := _named(primary.get("id"), primary.get("name"))):
            return found

    return _named(prop.get("managerId"), prop.get("managerName"))


def _named(user_id: Any, name: Any) -> NamedRef | None:
    if isinstance(user_id, str) and user_id and isinstance(name, str) and name:
        return NamedRef(user_id, name)

    return None


def _error_code(response: httpx.Response) -> str | None:
    try:
        code = response.json()["error"]["code"]
    except (ValueError, KeyError, TypeError):
        return None

    return code if isinstance(code, str) else None
