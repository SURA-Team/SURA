"""Montagem da unidade de refresh a partir dos repositorios de sessao e de refresh token."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from auth_api.application.ports.device_repository import DeviceRepository
from auth_api.application.ports.refresh_token_repository import RefreshTokenRepository
from auth_api.application.ports.session_refresh_unit import SessionRefreshUnit
from auth_api.application.ports.session_repository import SessionRepository
from auth_api.infrastructure.repositories.in_memory_refresh_token_repository import (
    InMemoryRefreshTokenRepository,
)
from auth_api.infrastructure.repositories.in_memory_session_refresh_unit import (
    InMemorySessionRefreshUnit,
)
from auth_api.infrastructure.repositories.in_memory_session_repository import (
    InMemorySessionRepository,
)
from auth_api.infrastructure.repositories.postgres_refresh_token_repository import (
    PostgresRefreshTokenRepository,
)
from auth_api.infrastructure.repositories.postgres_session_refresh_unit import (
    PostgresSessionRefreshUnit,
)
from auth_api.infrastructure.repositories.postgres_session_repository import (
    PostgresSessionRepository,
)


def build_session_refresh_unit(
    session_repository: SessionRepository,
    refresh_token_repository: RefreshTokenRepository,
    *,
    clock: Callable[[], datetime] | None = None,
    device_repository: DeviceRepository | None = None,
) -> SessionRefreshUnit:
    """Monta a unidade atomica do refresh, ou falha rapido se o par nao a permite.

    Sessao e refresh token precisam estar no MESMO backend, e no PostgreSQL precisam
    compartilhar a mesma fabrica de sessoes SQLAlchemy: so assim a decisao, a rotacao e
    a criacao da sessao sucessora cabem numa unica transacao. Nao existe alternativa
    nao atomica.

    `device_repository` so e usado pela unidade em memoria, para revalidar a revogacao
    do dispositivo sob o lock. No PostgreSQL o dispositivo e travado por SQL na mesma
    transacao.
    """

    effective_clock = clock or (lambda: datetime.now(UTC))

    if isinstance(session_repository, InMemorySessionRepository) and isinstance(
        refresh_token_repository,
        InMemoryRefreshTokenRepository,
    ):
        return InMemorySessionRefreshUnit(
            session_repository,
            refresh_token_repository,
            clock=effective_clock,
            device_repository=device_repository,
        )

    if isinstance(session_repository, PostgresSessionRepository) and isinstance(
        refresh_token_repository,
        PostgresRefreshTokenRepository,
    ):
        if session_repository.session_factory is not refresh_token_repository.session_factory:
            raise ValueError(
                "Os repositorios de sessao e de refresh token devem compartilhar a mesma "
                "fabrica de sessoes SQLAlchemy para que o refresh seja atomico."
            )

        return PostgresSessionRefreshUnit(
            session_repository.session_factory,
            clock=effective_clock,
            inactivity_timeout_seconds=session_repository.inactivity_timeout_seconds,
            absolute_timeout_seconds=session_repository.absolute_timeout_seconds,
        )

    raise ValueError(
        "SESSION_REPOSITORY_BACKEND e REFRESH_TOKEN_REPOSITORY_BACKEND devem usar o "
        "mesmo backend (memory+memory ou postgres+postgres): o refresh exige uma unica "
        "unidade transacional sobre sessoes e refresh tokens."
    )
