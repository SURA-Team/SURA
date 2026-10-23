"""Arvore de cargos de Estrutura Organizacional para as travas do ADR-030 (TASK-USER-017).

Chama `getJobTitleAncestors` (`GET /job-titles/{id}/ancestors`), de consumo interno do
Servico de Usuarios, pelo mesmo cliente, circuit breaker e repasse do Bearer da validacao
do vinculo (`OrgApiStructureDirectory`).

PENDENTE: o contrato marca `getJobTitleAncestors` como `APROVADO_NAO_IMPLEMENTADO`, e o
org-api ainda nao tem a rota. Ate la, a resposta dele nao e utilizavel e a transferencia
que depende da arvore responde 503 (fail closed); a do `admin` com a permissao sem escopo
nao consulta a arvore.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from users_api.application.ports.invitation import StructureUnavailableError
from users_api.infrastructure.clients.org_api_structure_directory import (
    JOB_TITLES_READ,
    OrgApiStructureDirectory,
)

JOB_TITLE_NOT_FOUND = "JOB_TITLE_NOT_FOUND"


class OrgApiJobTitleHierarchy:
    def __init__(self, directory: OrgApiStructureDirectory) -> None:
        self._directory = directory

    def ancestors(
        self, job_title_id: str, access_token: str, correlation_id: str | None
    ) -> tuple[str, ...]:
        """Identificadores dos cargos superiores, do imediato ao topo.

        Cargo desconhecido (`JOB_TITLE_NOT_FOUND`) nao tem superior: a trava recusa.
        """

        data = self._directory.get_data(
            f"job-titles/{quote(job_title_id, safe='')}/ancestors",
            JOB_TITLES_READ,
            JOB_TITLE_NOT_FOUND,
            access_token,
            correlation_id,
        )
        if data is None:
            return ()

        return _ids(data.get("ancestors"))


def _ids(items: Any) -> tuple[str, ...]:
    if not isinstance(items, list):
        raise StructureUnavailableError

    ids = []
    for item in items:
        item_id = item.get("id") if isinstance(item, dict) else None
        if not isinstance(item_id, str) or not item_id:
            raise StructureUnavailableError
        ids.append(item_id)

    return tuple(ids)
