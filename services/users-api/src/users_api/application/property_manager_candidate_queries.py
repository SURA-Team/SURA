"""`listPropertyManagerCandidates`: candidatos a responsavel de propriedade (TASK-USER-011).

Candidato e o usuario `active` cujos perfis concedem `structures.properties.manage`, com o
mesmo calculo de `getUserAuthorization`. A busca, a ordem e o corte sao feitos aqui, e nao
no banco, para ignorar acento sem depender da extensao `unaccent` do PostgreSQL.

A concessao sem escopo (e o `admin`) vale em qualquer propriedade. A concessao so com o
escopo `property` vale so quando `property_id` e a propriedade do vinculo oficial do
candidato; sem `property_id`, como no cadastro de uma propriedade nova, ou sem vinculo, ela
nao conta (ADR-007; SPEC-020, D7; DEC-016, q4).
"""

from __future__ import annotations

import json
import logging
import sys
import unicodedata

from sura_common.logging import build_log_record

from users_api.application.ports.authorization_repository import AuthorizationRepository
from users_api.domain.authorization import ADMIN_ROLE_CODE
from users_api.domain.user import PropertyManagerCandidate

# Declarada e registrada por Estrutura Organizacional (TASK-ORG-020).
PROPERTY_MANAGER_PERMISSION = "structures.properties.manage"
LOGGER_NAME = "users_api.property_manager_candidates"


class PropertyManagerCandidateQueries:
    def __init__(
        self,
        authorization: AuthorizationRepository,
        env: str,
        logger: logging.Logger | None = None,
    ) -> None:
        self._authorization = authorization
        self._env = env
        self._logger = logger or _json_stdout_logger(LOGGER_NAME)

    def search(
        self,
        query: str | None,
        limit: int,
        correlation_id: str,
        property_id: str | None = None,
    ) -> tuple[PropertyManagerCandidate, ...]:
        """Candidatos com `query` no nome ou no e-mail, sem caixa e sem acento.

        `query` vazia devolve o inicio da lista. Ordena pelo nome, com desempate por `id`.
        """

        needle = normalize_search_text(query or "")
        matches = [
            user
            for user in self.candidates(property_id)
            if needle in normalize_search_text(user.name or "")
            or needle in normalize_search_text(user.email)
        ]
        matches.sort(key=lambda user: (normalize_search_text(user.name or ""), user.user_id))
        result = tuple(matches[:limit])

        self._log(correlation_id, limit, len(result))

        return result

    def candidates(self, property_id: str | None = None) -> list[PropertyManagerCandidate]:
        """Todos os candidatos, sem busca, ordem nem corte.

        E o criterio que `lookupUsersByIds` reaproveita para `managerCandidate` (SPEC-013,
        T005): `active`, com a permissao pelo calculo de `getUserAuthorization` e com nome.
        """

        roles = set(
            self._authorization.list_roles_granting(PROPERTY_MANAGER_PERMISSION, with_scope=False)
        )
        if PROPERTY_MANAGER_PERMISSION in self._authorization.list_active_permission_codes():
            # O `admin` recebe todas as permissoes registradas e nao descontinuadas (ADR-030).
            roles.add(ADMIN_ROLE_CODE)

        users = self._authorization.list_active_users_with_roles(sorted(roles)) if roles else []
        if property_id is not None:
            scoped_roles = self._authorization.list_roles_granting(
                PROPERTY_MANAGER_PERMISSION, with_scope=True
            )
            if scoped_roles:
                users += self._authorization.list_active_users_with_roles(
                    sorted(scoped_roles), property_id
                )
        unique = {user.user_id: user for user in users}.values()

        # Sem nome, o item nao cabe no schema de `PropertyManagerCandidate`, que exige `name`.
        return [user for user in unique if user.name is not None]

    def _log(self, correlation_id: str, limit: int, items_count: int) -> None:
        """Log JSON em camelCase (ADR-010), com a correlacao e sem o valor de `query`."""

        record = build_log_record(
            level="INFO",
            service="users-api",
            env=self._env,
            message="Busca de candidatos a responsavel de propriedade",
            eventType="property_manager_candidates_search",
            correlationId=correlation_id,
            limit=limit,
            itemsCount=items_count,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))


def normalize_search_text(text: str) -> str:
    """Texto sem acento e sem caixa: NFKD, sem marcas combinantes e com `casefold`."""

    decomposed = unicodedata.normalize("NFKD", text)

    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


def _json_stdout_logger(name: str) -> logging.Logger:
    """Uma linha JSON por registro na saida padrao, independente do logger raiz."""

    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False

    return logger
