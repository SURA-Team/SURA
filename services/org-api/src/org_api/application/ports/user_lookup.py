"""Port da consulta de usuarios por identificador no Servico de Usuarios
(`lookupUsersByIds`, TASK-DOC-084; SPEC-013, research D3 e D4)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


class UserLookupUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a consulta por identificador."""


@dataclass(frozen=True, slots=True)
class UserLookupItem:
    """Usuario devolvido por `lookupUsersByIds` (`UserLookupItem` do contrato de Usuarios).

    `name` e None enquanto o usuario nao concluiu o autocadastro. `manager_candidate`
    segue o criterio de `listPropertyManagerCandidates`, inclusive o escopo (SPEC-020).
    `status` e a situacao do usuario, e `sector_collaborator` so vem quando o setor e
    informado (SPEC-009, D4).
    """

    id: str
    name: str | None
    manager_candidate: bool
    status: str | None = None
    sector_collaborator: bool | None = None
    # Propriedade e cargo do vinculo oficial vigente; None sem vinculo (SPEC-013, research
    # D10). Estrutura Organizacional os troca pelos nomes e nao os devolve.
    property_id: str | None = None
    job_title_id: str | None = None


class UserLookup(Protocol):
    """Consulta usuarios pelo identificador, em qualquer situacao.

    Os dados pertencem ao Servico de Usuarios (ADR-001 e ADR-016): nada e replicado no
    banco de Estrutura Organizacional (FR-007).
    """

    def lookup(
        self,
        user_ids: Sequence[str],
        property_id: str | None = None,
        sector_id: str | None = None,
    ) -> Mapping[str, UserLookupItem]:
        """Devolve os usuarios encontrados, pelo identificador; os inexistentes ficam fora.

        Com `property_id`, quem tem `structures.properties.manage` so com o escopo
        `property` e candidato nessa propriedade, se for a do vinculo oficial dele
        (SPEC-020). Com `sector_id`, que exige `property_id`, cada item diz se o usuario e
        colaborador do setor ali (SPEC-009). Lanca UserLookupUnavailableError quando a
        consulta nao pode ser feita.
        """
        ...
