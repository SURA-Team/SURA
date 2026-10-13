"""Catalogo de cargos enquanto a TASK-ORG-004 nao existe.

Sem catalogo, nenhum cargo existe: todo identificador informado e desconhecido, e o
cadastro de setor com cargos responde HTTP 400 `VALIDATION_ERROR` no campo
`jobTitleIds`, que e o "cargos invalidos" previsto no contrato. Um setor sem cargos
pode ser cadastrado normalmente.
"""

from __future__ import annotations

from org_api.domain.job_title import JobTitleRef


class EmptyJobTitleCatalog:
    """Adaptador de catalogo vazio."""

    def find_by_ids(self, job_title_ids: tuple[str, ...]) -> dict[str, JobTitleRef]:
        del job_title_ids

        return {}
