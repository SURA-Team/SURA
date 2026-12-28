"""Concessao das permissoes de Tarefas a todos os perfis (SPEC-035, T026 e D3; SPEC-036, D2;
DEC-023 q1).

Uso: `python -m users_api.grant_permissions_to_all_roles`. Comando de implantacao: roda uma
vez em cada ambiente, depois do registro do catalogo `tasks`
(`python -m tasks_api.register_permission_catalog`). Acrescenta `tasks.tasks.create`,
`tasks.tasks.read` e `tasks.tasks.update`, sem escopo, a todos os perfis existentes, pelo
mesmo caso de uso de `replaceRolePermissions` (Vinculos -> Perfis): sem retirar nenhuma
permissao, com a invalidacao do cache de autorizacao (ADR-030) e um evento de auditoria por
perfil alterado. O perfil que ja tem as tres nao muda, o que tem so as duas da SPEC-035
recebe a terceira, e repetir o comando nao muda nada. O `admin` ja as recebe pelo ADR-030 e
fica de fora.

Termina com codigo de saida 1 quando o catalogo `tasks` ainda nao foi registrado ou
quando a gravacao de um perfil falha; os perfis ja alterados continuam alterados, e a
nova execucao completa o resto.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import httpx
from sqlalchemy.exc import SQLAlchemyError
from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from users_api.application.errors import AuthorizationCacheUnavailableError
from users_api.application.ports.authorization_repository import RoleRepository
from users_api.application.role_service import RoleService
from users_api.domain.authorization import Grant, Role
from users_api.domain.permissions import ROLES_UPDATE, GrantedPermission, Principal
from users_api.infrastructure.audit_trail import (
    SERVICE_NAME,
    StructuredLogAuditTrail,
    _json_stdout_logger,
)
from users_api.infrastructure.auth_api_cache_invalidator import (
    AuthApiAuthorizationCacheInvalidator,
)
from users_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.settings import UsersSettings, load_users_settings

LOGGER_NAME = "users_api.grant_permissions_to_all_roles"
TASKS_CATALOG = "tasks"
PERMISSIONS_TO_GRANT: tuple[str, ...] = (
    "tasks.tasks.create",
    "tasks.tasks.read",
    "tasks.tasks.update",
)
PAGE_SIZE = 100
# O comando age como o sistema: a auditoria sai sem usuario, e so a permissao de
# alterar perfis e usada, para passar pelo mesmo caso de uso da tela.
SYSTEM_PRINCIPAL = Principal(permissions=(GrantedPermission(ROLES_UPDATE),), user_id=None)


class CatalogNotRegisteredError(Exception):
    """O catalogo `tasks` ainda nao tem as permissoes: rode o registro do tasks-api antes."""

    def __init__(self, missing: Sequence[str]) -> None:
        super().__init__(", ".join(missing))
        self.missing = tuple(missing)


@dataclass(frozen=True, slots=True)
class GrantSummary:
    changed: tuple[str, ...]
    unchanged: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Commands:
    repository: RoleRepository
    service: RoleService


def grant_to_all_roles(
    repository: RoleRepository,
    service: RoleService,
    correlation_id: str,
    permissions: Sequence[str] = PERMISSIONS_TO_GRANT,
) -> GrantSummary:
    """Acrescenta as permissoes que faltam a cada perfil nao protegido."""

    active = {
        permission.code
        for permission in repository.list_catalog(TASKS_CATALOG, include_discontinued=False)
    }
    missing = [code for code in permissions if code not in active]
    if missing:
        raise CatalogNotRegisteredError(missing)

    changed: list[str] = []
    unchanged: list[str] = []
    for role in _all_roles(repository):
        if role.protected:
            continue
        granted = {grant.code for grant in role.permissions}
        new_grants = [Grant(code) for code in permissions if code not in granted]
        if not new_grants:
            unchanged.append(role.code)
            continue
        service.replace_permissions(
            SYSTEM_PRINCIPAL, role.code, [*role.permissions, *new_grants], correlation_id
        )
        changed.append(role.code)

    return GrantSummary(changed=tuple(changed), unchanged=tuple(unchanged))


def build_commands(settings: UsersSettings) -> Commands:
    """Monta o caso de uso com os mesmos adaptadores da rota `replaceRolePermissions`."""

    repository = PostgresAuthorizationRepository(
        create_session_factory(create_database_engine(settings.database_url))
    )
    invalidator = AuthApiAuthorizationCacheInvalidator(
        client=httpx.Client(
            base_url=settings.auth_api_base_url,
            timeout=settings.auth_api_timeout_seconds,
        ),
        max_retries=settings.auth_api_max_retries,
    )
    service = RoleService(repository, invalidator, StructuredLogAuditTrail(env=settings.sura_env))
    return Commands(repository=repository, service=service)


def main(
    settings: UsersSettings | None = None,
    commands_factory: Callable[[UsersSettings], Commands] = build_commands,
) -> int:
    logger = _json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()
    env = settings.sura_env if settings is not None else "unknown"

    try:
        settings = settings or load_users_settings()
        env = settings.sura_env
        commands = commands_factory(settings)
        summary = grant_to_all_roles(commands.repository, commands.service, correlation_id)
    except CatalogNotRegisteredError as exc:
        logger.error(
            _record(
                env,
                "ERROR",
                "Catalogo tasks nao registrado: rode python -m "
                "tasks_api.register_permission_catalog antes",
                correlation_id,
                reason="catalog_not_registered",
                missing=list(exc.missing),
            )
        )
        return 1
    except (AuthorizationCacheUnavailableError, SQLAlchemyError, ValueError) as exc:
        # So o nome da excecao: a mensagem do banco pode trazer a URL de conexao.
        logger.error(
            _record(
                env,
                "ERROR",
                "Falha na concessao das permissoes de Tarefas",
                correlation_id,
                reason=type(exc).__name__,
            )
        )
        return 1

    logger.info(
        _record(
            env,
            "INFO",
            "Permissoes de Tarefas concedidas a todos os perfis",
            correlation_id,
            changed=list(summary.changed),
            unchanged=list(summary.unchanged),
        )
    )
    return 0


def _all_roles(repository: RoleRepository) -> list[Role]:
    roles: list[Role] = []
    offset = 0
    while True:
        page, total = repository.list_roles(offset, PAGE_SIZE)
        roles.extend(page)
        offset += PAGE_SIZE
        if not page or offset >= total:
            return roles


def _record(env: str, level: str, message: str, correlation_id: str, **fields: Any) -> str:
    record = build_log_record(
        level=level,
        service=SERVICE_NAME,
        env=env,
        message=message,
        eventType="grant_permissions_to_all_roles",
        permissions=list(PERMISSIONS_TO_GRANT),
        correlationId=correlation_id,
        **fields,
    )
    return json.dumps(record, ensure_ascii=False)


if __name__ == "__main__":
    sys.exit(main())
