"""Carga inicial do ambiente local, com dados ficticios (TASK-USER-001).

Uso: `python -m users_api.seed_local`. Recusa rodar fora de SURA_ENV=local, e nao fica
nas migrations, para nao chegar a outros ambientes. Repetir nao duplica usuarios.
"""

from __future__ import annotations

import sys

from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.authorization import ADMIN_ROLE_CODE
from users_api.domain.user import UserStatus
from users_api.infrastructure.database import (
    UserModel,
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
)

# O usuario de desenvolvimento recebe o `admin`, criado pela migration (TASK-USER-004).
LOCAL_USER_ROLES: tuple[tuple[str, str], ...] = (("dev-user-local", ADMIN_ROLE_CODE),)


def seed_local_users(settings: UsersSettings, session_factory: sessionmaker[Session]) -> int:
    """Insere os usuarios cujo id e e-mail ainda nao existem e devolve quantos foram inseridos."""

    if settings.sura_env != "local":
        raise RuntimeError("A carga inicial so roda com SURA_ENV=local.")

    inserted = 0

    with session_factory.begin() as session:
        for user_id, email, status in LOCAL_USERS:
            already_seeded = (
                session.get(UserModel, user_id) is not None
                or session.query(UserModel).filter_by(email=email).first() is not None
            )
            if not already_seeded:
                session.add(UserModel(id=user_id, email=email, status=status.value))
                inserted += 1

        session.flush()
        for user_id, role_code in LOCAL_USER_ROLES:
            user_exists = session.get(UserModel, user_id) is not None
            if user_exists and session.get(UserRoleModel, (user_id, role_code)) is None:
                session.add(UserRoleModel(user_id=user_id, role_code=role_code))

    return inserted


def main() -> int:
    settings = load_users_settings()
    factory = create_session_factory(create_database_engine(settings.database_url))
    inserted = seed_local_users(settings, factory)
    print(f"Carga inicial local: {inserted} usuario(s) inserido(s).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
