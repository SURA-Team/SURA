"""Perfis, vinculo oficial, lista de perfis e nomes, no Servico de Usuarios (SPEC-002, R1).

Rotas internas com o token de servico para `usuarios` (ADR-031), sem cache e sem replica
(ADR-054, item 8):

- `getUserAuthorization` (`GET /users/{id}/authorization`): so `roles` e lido;
- `getUserOfficialLink` (`GET /users/{id}/official-link`);
- `listRoleDirectory` (`GET /roles/directory`, D1 do plano);
- `lookupUsersByIds` (`GET /users/lookup`).

O usuario desconhecido (404) nao tem perfil nem vinculo. Qualquer outra falha vira
`DirectoryUnavailableError`, e quem chama nega o que dependia dela (ADR-007).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any, TypeVar
from urllib.parse import quote

import httpx

from files_api.application.ports.user_access_directory import (
    DirectoryUnavailableError,
    OfficialLink,
    RoleEntry,
)
from files_api.domain.access import ADMIN_ROLE
from files_api.infrastructure.clients.internal_http import InternalHttpCaller

LOOKUP_MAX_IDS = 100
OK_OR_NOT_FOUND = frozenset({httpx.codes.OK, httpx.codes.NOT_FOUND})
T = TypeVar("T")


class UsersApiAccessClient:
    """Implementa a porta `UserAccessDirectory`."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def get_roles(self, user_id: str, correlation_id: str | None) -> frozenset[str]:
        response = self._caller.get(
            f"users/{quote(user_id, safe='')}/authorization",
            correlation_id=correlation_id,
            accepted_status_codes=OK_OR_NOT_FOUND,
        )
        if response.status_code == httpx.codes.NOT_FOUND:
            self._caller.record_success()
            return frozenset()
        return self._parse(response, correlation_id, _parse_roles)

    def get_official_link(self, user_id: str, correlation_id: str | None) -> OfficialLink | None:
        response = self._caller.get(
            f"users/{quote(user_id, safe='')}/official-link",
            correlation_id=correlation_id,
            accepted_status_codes=OK_OR_NOT_FOUND,
        )
        if response.status_code == httpx.codes.NOT_FOUND:
            self._caller.record_success()
            return None
        return self._parse(response, correlation_id, _parse_official_link)

    def list_roles(self, correlation_id: str | None) -> tuple[RoleEntry, ...]:
        response = self._caller.get("roles/directory", correlation_id=correlation_id)
        roles = self._parse(response, correlation_id, _parse_role_directory)
        return tuple(
            sorted(
                (role for role in roles if role.code != ADMIN_ROLE),
                key=lambda role: (role.name.lower(), role.code),
            )
        )

    def lookup_users(
        self,
        user_ids: Iterable[str],
        correlation_id: str | None,
    ) -> dict[str, str]:
        unique_ids = list(dict.fromkeys(user_ids))
        names: dict[str, str] = {}
        for start in range(0, len(unique_ids), LOOKUP_MAX_IDS):
            chunk = unique_ids[start : start + LOOKUP_MAX_IDS]
            response = self._caller.get(
                "users/lookup",
                params=[("id", user_id) for user_id in chunk],
                correlation_id=correlation_id,
            )
            names.update(self._parse(response, correlation_id, _parse_names))
        return names

    def _parse(
        self,
        response: httpx.Response,
        correlation_id: str | None,
        parse: Callable[[Any], T],
    ) -> T:
        try:
            result = parse(response.json()["data"])
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DirectoryUnavailableError(self._caller.dependency) from exc
        self._caller.record_success()
        return result


def _parse_roles(data: Any) -> frozenset[str]:
    roles = data["roles"]
    if not isinstance(roles, list) or not all(isinstance(role, str) for role in roles):
        raise TypeError("roles deve ser uma lista de codigos.")
    return frozenset(roles)


def _parse_official_link(data: Any) -> OfficialLink | None:
    link = data.get("officialLink")
    if link is None:
        return None
    property_id = link["propertyId"]
    sector_id = link.get("sectorId")
    if not isinstance(property_id, str) or (sector_id is not None and not isinstance(sector_id, str)):
        raise TypeError("Vinculo oficial em formato invalido.")
    return OfficialLink(property_id=property_id, sector_id=sector_id)


def _parse_role_directory(data: Any) -> list[RoleEntry]:
    items = data["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")
    entries = []
    for item in items:
        code, name = item["code"], item["name"]
        if not isinstance(code, str) or not isinstance(name, str):
            raise TypeError("Perfil em formato invalido.")
        entries.append(RoleEntry(code=code, name=name))
    return entries


def _parse_names(data: Any) -> dict[str, str]:
    items = data["items"]
    if not isinstance(items, list):
        raise TypeError("items deve ser uma lista.")
    names = {}
    for item in items:
        user_id, name = item["id"], item["name"]
        if not isinstance(user_id, str) or not isinstance(name, str):
            raise TypeError("Usuario em formato invalido.")
        names[user_id] = name
    return names
