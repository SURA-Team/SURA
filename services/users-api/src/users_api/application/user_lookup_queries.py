"""`lookupUsersByIds`: usuarios por identificador, para Estrutura Organizacional (SPEC-013, T005).

Estrutura Organizacional confere os responsaveis da propriedade e busca os nomes deles por
esta consulta, sem depender dos primeiros resultados de `listPropertyManagerCandidates`
(TASK-DOC-084; pesquisa D3 e D4 da SPEC-013).

Cada identificador encontrado volta uma vez, na posicao da primeira ocorrencia, em qualquer
situacao do usuario; os inexistentes ficam de fora. `managerCandidate` reaproveita o
criterio de `listPropertyManagerCandidates`, inclusive o escopo por `propertyId`
(SPEC-020): quem tem `structures.properties.manage` so com o escopo `property` e candidato
so quando `propertyId` e a propriedade do vinculo oficial dele.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence

from sura_common.logging import build_log_record

from users_api.application.ports.user_repository import UserRepository
from users_api.application.property_manager_candidate_queries import (
    PropertyManagerCandidateQueries,
    _json_stdout_logger,
)
from users_api.domain.user import UserLookupItem

LOGGER_NAME = "users_api.users_lookup"


class UserLookupQueries:
    def __init__(
        self,
        users: UserRepository,
        candidates: PropertyManagerCandidateQueries,
        env: str,
        logger: logging.Logger | None = None,
    ) -> None:
        self._users = users
        self._candidates = candidates
        self._env = env
        self._logger = logger or _json_stdout_logger(LOGGER_NAME)

    def lookup(
        self, user_ids: Sequence[str], property_id: str | None, correlation_id: str
    ) -> tuple[UserLookupItem, ...]:
        """Os usuarios encontrados, na ordem dos identificadores informados."""

        unique = list(dict.fromkeys(user_ids))
        names = self._users.names_by_ids(unique)
        candidate_ids: set[str] = set()
        links: dict[str, tuple[str, str]] = {}
        if names:
            candidate_ids = {
                candidate.user_id for candidate in self._candidates.candidates(property_id)
            }
            # Propriedade e cargo do vinculo, para Estrutura Organizacional mostrar os nomes
            # (SPEC-013, research D10).
            links = self._users.official_links_by_ids(list(names))

        items = tuple(
            UserLookupItem(
                user_id,
                names[user_id],
                manager_candidate=user_id in candidate_ids,
                property_id=links[user_id][0] if user_id in links else None,
                job_title_id=links[user_id][1] if user_id in links else None,
            )
            for user_id in unique
            if user_id in names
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
