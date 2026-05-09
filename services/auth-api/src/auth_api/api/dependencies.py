"""Dependencias HTTP do auth-api."""

from __future__ import annotations

from auth_api.application.ports.audit_event import AuditEventPort
from auth_api.application.ports.refresh_token_repository import RefreshTokenRepositoryPort
from auth_api.application.services.logout_service import LogoutService
from auth_api.infrastructure.persistence import MemoryRefreshTokenRepository
from auth_api.infrastructure.security.audit_service import LoggingAuditService

_refresh_token_repository = MemoryRefreshTokenRepository()
_audit_event = LoggingAuditService()


def get_refresh_token_repository() -> RefreshTokenRepositoryPort:
    """Retorna o repositorio de sessoes usado pela API.

    A implementacao em memoria e temporaria. Quando a persistencia definitiva
    estiver pronta, este ponto de injecao podera trocar a implementacao sem
    alterar a rota nem o caso de uso.
    """

    return _refresh_token_repository


def get_audit_event() -> AuditEventPort:
    """Retorna o registrador de auditoria usado pelo logout."""

    return _audit_event


def get_logout_service() -> LogoutService:
    """Monta o caso de uso de logout com as dependencias atuais."""

    return LogoutService(
        refresh_token_repository=get_refresh_token_repository(),
        audit_event=get_audit_event(),
    )
