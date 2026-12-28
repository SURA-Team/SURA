"""Situacao e nome dos colaboradores pelo Servico de Usuarios (SPEC-040, T023; D4 e D5).

`lookupUserDirectory` (`GET /users/directory/lookup`) e operacao interna sem credencial de
usuario: o chamador e o notifications-api, com o token de servico para `usuarios`
(ADR-031), que `InternalHttpCaller` envia. A resposta traz `id`, `name` e `status`, entre
outros campos que o despacho nao usa. Copiado do tasks-api e reduzido ao `lookup`.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from notifications_api.application.errors import DependencyUnavailableError
from notifications_api.application.ports.user_directory import (
    LOOKUP_MAX_IDS,
    DirectoryEntry,
)
from notifications_api.infrastructure.clients.internal_http import InternalHttpCaller

LOOKUP_PATH = "users/directory/lookup"


class UsersApiDirectoryClient:
    """Implementa a porta `UserDirectory` sobre o Servico de Usuarios."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        """Colaboradores em qualquer situacao; o identificador sem usuario fica de fora.

        Mais de 100 identificadores viram varias chamadas, na ordem recebida. A falha de
        qualquer lote vira `DependencyUnavailableError`.
        """

        unique_ids = list(dict.fromkeys(ids))
        entries: list[DirectoryEntry] = []
        for start in range(0, len(unique_ids), LOOKUP_MAX_IDS):
            chunk = unique_ids[start : start + LOOKUP_MAX_IDS]
            response = self._caller.get(
                LOOKUP_PATH,
                params=[("id", user_id) for user_id in chunk],
                correlation_id=correlation_id,
            )
            try:
                items = response.json()["data"]["items"]
                if not isinstance(items, list):
                    raise TypeError("items deve ser uma lista.")
                entries.extend(_parse_entry(item) for item in items)
            except (ValueError, KeyError, TypeError) as exc:
                self._caller.record_invalid_response(correlation_id, exc)
                raise DependencyUnavailableError(self._caller.dependency) from exc
            self._caller.record_success()

        return entries


def _parse_entry(item: Any) -> DirectoryEntry:
    if not isinstance(item, dict):
        raise TypeError("Item do diretorio em formato invalido.")
    return DirectoryEntry(
        id=_str(item["id"]),
        status=_str(item["status"]),
        name=_optional_str(item.get("name")),
    )


def _str(value: Any) -> str:
    if not isinstance(value, str):
        raise TypeError("Campo de texto em formato invalido.")
    return value


def _optional_str(value: Any) -> str | None:
    return None if value is None else _str(value)
