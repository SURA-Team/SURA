"""Gestor organizacional de uma propriedade e um setor (SPEC-035, D11, ADR-046).

Atende `resolveOrganizationalManager`, chamada pelo Servico de Gerenciamento de Tarefas
para passar ao gestor a tarefa cujo responsavel foi inativado. Nao confere permissao de
usuario: o chamador e autenticado pelo token de servico (ADR-031).

Fonte disponivel hoje: so a propriedade (`RN-ORG-115`), pelo `manager_id` do cadastro.
Os responsaveis especificos do setor (SPEC-009) e a lista de responsaveis da propriedade
(SPEC-013) ainda nao estao na `dev`; quando entrarem, a fonte `sector` (`RN-ORG-114`) e o
principal da lista passam a valer aqui, sem mudar a resposta (contrato, `x-sura-pendencias`).
O `sector_id` e recebido, mas ainda nao muda o resultado.
"""

from __future__ import annotations

from dataclasses import dataclass

from org_api.application.ports.property_repository import PropertyRepository
from org_api.domain.property import PropertyStatus

SOURCE_PROPERTY = "property"


@dataclass(frozen=True, slots=True)
class OrganizationalManager:
    """Gestor resolvido; os dois campos nulos quando nenhuma regra se aplica."""

    manager_id: str | None
    source: str | None


NO_MANAGER = OrganizationalManager(manager_id=None, source=None)


class OrganizationalManagerQueries:
    """Leitura do gestor organizacional, sem efeito colateral."""

    def __init__(self, properties: PropertyRepository) -> None:
        self._properties = properties

    def resolve(
        self, property_id: str, sector_id: str | None = None
    ) -> OrganizationalManager:
        # `sector_id`: fonte `sector` so com a SPEC-009 (RN-ORG-114).
        del sector_id
        prop = self._properties.get_by_id(property_id)
        # Propriedade inexistente ou inativa: sem gestor, sem 404 (RN-ORG-21).
        if prop is None or prop.status is not PropertyStatus.ACTIVE:
            return NO_MANAGER
        if not prop.data.manager_id:
            return NO_MANAGER

        return OrganizationalManager(manager_id=prop.data.manager_id, source=SOURCE_PROPERTY)
