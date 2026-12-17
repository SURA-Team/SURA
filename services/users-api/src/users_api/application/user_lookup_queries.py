"""`lookupUsersByIds`: usuarios por identificador, para Estrutura Organizacional (SPEC-013, T005).

Estrutura Organizacional confere os responsaveis da propriedade e busca os nomes deles por
esta consulta, sem depender dos primeiros resultados de `listPropertyManagerCandidates`
(TASK-DOC-084; pesquisa D3 e D4 da SPEC-013).

Cada identificador encontrado volta uma vez, na posicao da primeira ocorrencia, em qualquer
situacao do usuario; os inexistentes ficam de fora. `managerCandidate` reaproveita o
criterio de `listPropertyManagerCandidates`, inclusive o escopo por `propertyId`
(SPEC-020): quem tem `structures.properties.manage` so com o escopo `property` e candidato
so quando `propertyId` e a propriedade do vinculo oficial dele.

Cada item traz a situacao do usuario e, com `sectorId`, se ele e colaborador do setor na
propriedade (`sectorCollaborator`), para Estrutura Organizacional conferir quem entra na
lista de responsaveis do setor (SPEC-009, D4). Com vinculo oficial, cada item traz tambem a
propriedade e o cargo dele, lidos no mesmo registro, para Estrutura Organizacional mostrar
os nomes (SPEC-013, research D10).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence

from sura_common.logging import build_log_record

from users_api.application.ports.user_lookup_repository import UserLookupRepository
from users_api.application.property_manager_candidate_queries import (
    PropertyManagerCandidateQueries,
    _json_stdout_logger,
)
from users_api.domain.user import UserLookupItem

LOGGER_NAME = "users_api.users_lookup"


class UserLookupQueries:
    def __init__(
        self,
        users: UserLookupRepository,
        candidates: PropertyManagerCandidateQueries,
        env: str,
        logger: logging.Logger | None = None,
    ) -> None:
        self._users = users
        self._candidates = candidates
        self._env = env
        self._logger = logger or _json_stdout_logger(LOGGER_NAME)

    def lookup(
        self,
        user_ids: Sequence[str],
        property_id: str | None,
        correlation_id: str,
        sector_id: str | None = None,
    ) -> tuple[UserLookupItem, ...]:
        """Os usuarios encontrados, na ordem dos identificadores informados.

        `sector_id` so vale com `property_id`; a rota recusa um sem o outro.
        """

        unique = list(dict.fromkeys(user_ids))
        records = self._users.find_by_ids(unique)
        candidate_ids: set[str] = set()
        if records:
            candidate_ids = {
                candidate.user_id for candidate in self._candidates.candidates(property_id)
            }

        items = tuple(
            UserLookupItem(
                user_id,
                records[user_id].name,
                manager_candidate=user_id in candidate_ids,
                status=records[user_id].status,
                sector_collaborator=(
                    records[user_id].is_sector_collaborator(property_id, sector_id)
                    if sector_id is not None and property_id is not None
                    else None
                ),
                property_id=records[user_id].property_id,
                job_title_id=records[user_id].job_title_id,
            )
            for user_id in unique
            if user_id in records
        )
        self._log(correlation_id, len(user_ids), len(items))

        return items

    def _log(self, correlation_id: str, ids_count: int, items_count: int) -> None:
        """Log JSON em camelCase (ADR-010), com a correlacao e sem os identificadores."""

        record = build_log_record(
            level="INFO",
            service="users-api",
            env=self._env,
            message="Consulta de usuarios por identificador",
            eventType="users_lookup",
            correlationId=correlation_id,
            idsCount=ids_count,
            itemsCount=items_count,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))
