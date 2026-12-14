"""Carga inicial do ambiente local, com dados ficticios (TASK-USER-001, TASK-USER-003,
TASK-USER-010 e TASK-USER-011).

Uso: `python -m users_api.seed_local`. Recusa rodar fora de SURA_ENV=local, e nao fica
nas migrations, para nao chegar a outros ambientes. Repetir nao duplica registros.
"""

from __future__ import annotations

import sys

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.property_manager_candidate_queries import (
    PROPERTY_MANAGER_PERMISSION,
)
from users_api.domain.authorization import ADMIN_ROLE_CODE
from users_api.domain.user import UserStatus
from users_api.infrastructure.database import (
    JobTitleRoleModel,
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.settings import UsersSettings, load_users_settings

LOCAL_USERS: tuple[tuple[str, str, UserStatus], ...] = (
    ("user-1", "adriana.almeida@exemplo.com", UserStatus.ACTIVE),
    ("user-2", "bruno.carvalho@exemplo.com", UserStatus.INACTIVE),
    ("user-3", "carla.dias@exemplo.com", UserStatus.INVITED),
    ("user-4", "diego.esteves@exemplo.com", UserStatus.REGISTRATION_PENDING),
    ("user-5", "elisa.farias@exemplo.com", UserStatus.INVITATION_EXPIRED),
    ("user-6", "fabio.gomes@exemplo.com", UserStatus.INVITATION_CANCELLED),
    ("user-7", "gabriela.heck@exemplo.com", UserStatus.BLOCKED),
    # Mesmo id e e-mail do AUTH_DEV_USER_* do infra/compose/.env.example da auth-api.
    ("dev-user-local", "admin@sura.local", UserStatus.ACTIVE),
    # Candidata e nao candidata a responsavel de propriedade (TASK-USER-011).
    ("user-8", "ana.prado@exemplo.com", UserStatus.ACTIVE),
    ("user-9", "mariana.souza@exemplo.com", UserStatus.ACTIVE),
)

PROPERTY_MANAGER_ROLE_CODE = "gerente-de-propriedade"

# O usuario de desenvolvimento recebe o `admin`, criado pela migration (TASK-USER-004).
LOCAL_USER_ROLES: tuple[tuple[str, str], ...] = (
    ("dev-user-local", ADMIN_ROLE_CODE),
    ("user-8", PROPERTY_MANAGER_ROLE_CODE),
    ("user-9", "recepcao"),
)

# Nome do autocadastro: so quem ja o concluiu tem nome.
LOCAL_NAMES: dict[str, tuple[str, str]] = {
    "user-1": ("Adriana", "Almeida"),
    "user-2": ("Bruno", "Carvalho"),
    "user-7": ("Gabriela", "Heck"),
    "dev-user-local": ("Administrador", "Local"),
    "user-8": ("Ana", "Prado"),
    "user-9": ("Mariana", "Souza"),
}

# Vinculo oficial (usuario, propriedade, setor, cargo). Na `property-1` sao colaboradores
# a user-1, a user-4 e a user-7; a `property-2` so tem convites e conta zero, como no
# exemplo de countPropertyUserLinks.
LOCAL_LINKS: tuple[tuple[str, str, str, str], ...] = (
    ("user-1", "property-1", "sector-reception", "job-title-receptionist"),
    ("user-2", "property-1", "sector-reception", "job-title-receptionist"),
    ("user-3", "property-1", "sector-kitchen", "job-title-cook"),
    ("user-4", "property-1", "sector-kitchen", "job-title-cook"),
    ("user-7", "property-1", "sector-reception", "job-title-receptionist"),
    ("user-5", "property-2", "sector-reception", "job-title-receptionist"),
    ("user-6", "property-2", "sector-kitchen", "job-title-cook"),
)


# Perfis ficticios: so o `admin` vem da migration, e ainda nao ha gestao de perfis
# (TASK-USER-010). `recepcao` segue o exemplo de getJobTitleRoles do contrato.
LOCAL_ROLES: tuple[tuple[str, str], ...] = (
    ("recepcao", "Recepção"),
    ("cozinha", "Cozinha"),
    (PROPERTY_MANAGER_ROLE_CODE, "Gerente de propriedade"),
)

# Concessao sem escopo. A permissao e de Estrutura Organizacional, e a carga nao registra
# o catalogo dela, para nao descontinuar as demais `structures.*` (TASK-USER-011).
# As de Tarefas vao a todos os perfis locais, como o comando
# `grant_permissions_to_all_roles` faz nos demais ambientes (SPEC-035, D3; SPEC-036, D2).
TASKS_PERMISSIONS: tuple[str, ...] = (
    "tasks.tasks.create",
    "tasks.tasks.read",
    "tasks.tasks.update",
)
LOCAL_ROLE_PERMISSIONS: tuple[tuple[str, str], ...] = (
    (PROPERTY_MANAGER_ROLE_CODE, PROPERTY_MANAGER_PERMISSION),
    *(
        (role_code, permission_code)
        for role_code, _ in LOCAL_ROLES
        for permission_code in TASKS_PERMISSIONS
    ),
)
MISSING_PERMISSION_MESSAGE = (
    f"Carga inicial local: a permissão {PROPERTY_MANAGER_PERMISSION} não está registrada, e o "
    f"perfil {PROPERTY_MANAGER_ROLE_CODE} ficou sem ela; rode antes o registro do catálogo de "
    "Estrutura Organizacional (TASK-ORG-020) e repita a carga."
)
MISSING_TASKS_PERMISSION_MESSAGE = (
    "Carga inicial local: as permissões de Tarefas não estão registradas, e os perfis locais "
    "ficaram sem elas; rode antes o registro do catálogo de Tarefas "
    "(python -m tasks_api.register_permission_catalog) e repita a carga."
)
MISSING_PERMISSION_MESSAGES: dict[str, str] = {
    PROPERTY_MANAGER_PERMISSION: MISSING_PERMISSION_MESSAGE,
    **{code: MISSING_TASKS_PERMISSION_MESSAGE for code in TASKS_PERMISSIONS},
}

# Perfis dos cargos usados nos vinculos acima, para o convite copiar (ADR-030).
LOCAL_JOB_TITLE_ROLES: tuple[tuple[str, str], ...] = (
    ("job-title-receptionist", "recepcao"),
    ("job-title-cook", "cozinha"),
)


def seed_local_users(settings: UsersSettings, session_factory: sessionmaker[Session]) -> int:
    """Insere os usuarios cujo id e e-mail ainda nao existem, e os vinculos deles.

    Devolve quantos usuarios foram inseridos.
    """

    if settings.sura_env != "local":
        raise RuntimeError("A carga inicial so roda com SURA_ENV=local.")

    inserted = 0

    with session_factory.begin() as session:
        for user_id, email, status in LOCAL_USERS:
            first_name, last_name = LOCAL_NAMES.get(user_id, (None, None))
            user = session.get(UserModel, user_id)
            if user is not None:
                # Banco criado pela carga da TASK-USER-001, anterior ao nome.
                if user.first_name is None and first_name:
                    user.first_name, user.last_name = first_name, last_name
                continue

            # E-mail ja usado por outro id (ex.: criado pela TASK-USER-005): nao derruba a carga.
            if session.query(UserModel).filter_by(email=email).first() is not None:
                continue

            session.add(
                UserModel(
                    id=user_id,
                    email=email,
                    status=status.value,
                    first_name=first_name,
                    last_name=last_name,
                )
            )
            inserted += 1

        # O vinculo referencia o usuario: grava os usuarios antes.
        session.flush()

        for user_id, property_id, sector_id, job_title_id in LOCAL_LINKS:
            # So para usuario da carga que existe; o vinculo referencia o usuario.
            if (
                session.get(UserModel, user_id) is not None
                and session.get(UserOfficialLinkModel, user_id) is None
            ):
                session.add(
                    UserOfficialLinkModel(
                        user_id=user_id,
                        property_id=property_id,
                        sector_id=sector_id,
                        job_title_id=job_title_id,
                    )
                )

        # Os perfis antes dos vinculos de usuario e de cargo, que os referenciam.
        for code, name in LOCAL_ROLES:
            if session.get(RoleModel, code) is None:
                session.add(RoleModel(code=code, name=name, protected=False))

        session.flush()
        for user_id, role_code in LOCAL_USER_ROLES:
            user_exists = session.get(UserModel, user_id) is not None
            if user_exists and session.get(UserRoleModel, (user_id, role_code)) is None:
                session.add(UserRoleModel(user_id=user_id, role_code=role_code))

        _grant_local_permissions(session)

        session.flush()
        # So o cargo ainda sem nenhum perfil: o que ja tem perfis, inclusive os trocados por
        # `replaceJobTitleRoles`, fica como esta, e a substituicao vale entre um `up` e outro.
        seeded = {job_title_id for job_title_id, _ in LOCAL_JOB_TITLE_ROLES}
        with_roles = set(
            session.scalars(
                select(JobTitleRoleModel.job_title_id)
                .where(JobTitleRoleModel.job_title_id.in_(seeded))
                .distinct()
            )
        )
        for job_title_id, role_code in LOCAL_JOB_TITLE_ROLES:
            if job_title_id not in with_roles:
                session.add(JobTitleRoleModel(job_title_id=job_title_id, role_code=role_code))

    return inserted


def _grant_local_permissions(session: Session) -> None:
    """Concede as permissoes ja registradas; sem o registro, pula so a concessao.

    No Compose, a carga roda no `users-api-carga`, depois do registro do catalogo
    (TASK-INFRA-019); fora dele, a ordem e de quem roda, e a falha aqui nao derruba a carga.
    """

    registered = set(
        session.scalars(select(PermissionModel.code).where(PermissionModel.discontinued.is_(False)))
    )
    warned: set[str] = set()
    for role_code, permission_code in LOCAL_ROLE_PERMISSIONS:
        if permission_code not in registered:
            message = MISSING_PERMISSION_MESSAGES[permission_code]
            if message not in warned:
                print(message)
                warned.add(message)
            continue

        granted = session.scalar(
            select(RolePermissionModel.id).where(
                RolePermissionModel.role_code == role_code,
                RolePermissionModel.permission_code == permission_code,
                RolePermissionModel.scope.is_(None),
            )
        )
        if granted is None:
            session.add(RolePermissionModel(role_code=role_code, permission_code=permission_code))


def main() -> int:
    settings = load_users_settings()
    factory = create_session_factory(create_database_engine(settings.database_url))
    inserted = seed_local_users(settings, factory)
    print(f"Carga inicial local: {inserted} usuario(s) inserido(s).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
