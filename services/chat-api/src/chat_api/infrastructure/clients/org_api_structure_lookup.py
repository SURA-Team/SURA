"""Nomes e situacao de propriedades e cargos (contrato de Estrutura Organizacional).

`lookupPropertiesByIds` (`GET /properties/lookup`) e `lookupJobTitlesByIds`
(`GET /job-titles/lookup`) sao operacoes internas sem credencial de usuario, com o Chat
como consumidor e o token de servico para `estrutura-organizacional` (ADR-031, T086),
que `InternalHttpCaller` envia. Devolvem itens em qualquer situacao; o identificador sem
registro fica de fora.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.ports.directory import LOOKUP_MAX_IDS, StructureRef
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller

PROPERTIES_LOOKUP_PATH = "properties/lookup"
JOB_TITLES_LOOKUP_PATH = "job-titles/lookup"


class OrgApiStructureLookupClient:
    """Implementa a porta `StructureLookup` sobre Estrutura Organizacional."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def lookup_properties(
        self, ids: Sequence[str], correlation_id: str | None
    ) -> list[StructureRef]:
        return self._lookup(PROPERTIES_LOOKUP_PATH, ids, correlation_id)

    def lookup_job_titles(
        self, ids: Sequence[str], correlation_id: str | None
    ) -> list[StructureRef]:
        return self._lookup(JOB_TITLES_LOOKUP_PATH, ids, correlation_id)

    def _lookup(
        self, path: str, ids: Sequence[str], correlation_id: str | None
    ) -> list[StructureRef]:
        unique_ids = list(dict.fromkeys(ids))
        refs: list[StructureRef] = []
        for start in range(0, len(unique_ids), LOOKUP_MAX_IDS):
            chunk = unique_ids[start : start + LOOKUP_MAX_IDS]
            response = self._caller.get(
                path,
                params=[("id", item_id) for item_id in chunk],
                correlation_id=correlation_id,
            )
            try:
                items = response.json()["data"]["items"]
                if not isinstance(items, list):
                    raise TypeError("items deve ser uma lista.")
                refs.extend(_parse_ref(item) for item in items)
            except (ValueError, KeyError, TypeError) as exc:
                self._caller.record_invalid_response(correlation_id, exc)
                raise DependencyUnavailableError(self._caller.dependency) from exc
            self._caller.record_success()

        return refs


def _parse_ref(item: Any) -> StructureRef:
    if not isinstance(item, dict):
        raise TypeError("Item em formato invalido.")
    values = (item["id"], item["name"], item["status"])
    if not all(isinstance(value, str) for value in values):
        raise TypeError("Campo de texto em formato invalido.")
    # `type` so vem nas propriedades (`PropertyLookupItem`); serve ao filtro de
    # Solicitacoes (SPEC-023, R10).
    property_type = item.get("type")
    if property_type is not None and not isinstance(property_type, str):
        raise TypeError("Campo de texto em formato invalido.")
    return StructureRef(
        id=item["id"], name=item["name"], status=item["status"], type=property_type
    )
