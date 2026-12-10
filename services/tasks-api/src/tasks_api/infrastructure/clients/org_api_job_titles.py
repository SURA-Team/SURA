"""Nomes de cargo em Estrutura Organizacional (`lookupJobTitlesByIds`; SPEC-035, T056).

`GET /job-titles/lookup` e operacao interna sem credencial de usuario, com o tasks-api
como consumidor e o token de servico para `estrutura-organizacional` (ADR-031), que
`InternalHttpCaller` envia. Devolve itens em qualquer situacao; o identificador sem
registro fica de fora. Copiado de `org_api_structure_lookup.py` do chat-api, so com os
cargos.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.job_titles import JobTitleRef
from tasks_api.application.ports.user_directory import LOOKUP_MAX_IDS
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller

JOB_TITLES_LOOKUP_PATH = "job-titles/lookup"


class OrgApiJobTitlesClient:
    """Implementa a porta `JobTitles` sobre Estrutura Organizacional."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[JobTitleRef]:
        unique_ids = list(dict.fromkeys(ids))
        refs: list[JobTitleRef] = []
        for start in range(0, len(unique_ids), LOOKUP_MAX_IDS):
            chunk = unique_ids[start : start + LOOKUP_MAX_IDS]
            response = self._caller.get(
                JOB_TITLES_LOOKUP_PATH,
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


def _parse_ref(item: Any) -> JobTitleRef:
    if not isinstance(item, dict):
        raise TypeError("Item em formato invalido.")
    values = (item["id"], item["name"], item["status"])
    if not all(isinstance(value, str) for value in values):
        raise TypeError("Campo de texto em formato invalido.")
    return JobTitleRef(id=item["id"], name=item["name"], status=item["status"])
