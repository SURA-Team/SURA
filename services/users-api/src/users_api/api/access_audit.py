"""Auditoria do acesso negado (`RN-AUTH-28`, `RN-AUTH-29`, TASK-AUTH-028).

O 401 e o 403 viram eventos distintos da categoria `security` do ADR-008, gravados pelos
tratadores de erro. O 403 da sessao restrita nao entra: nao e falta de permissao (ADR-026).
Nunca recebem o token.
"""

from __future__ import annotations

import logging
from uuid import uuid4

from fastapi import Request
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.api.dependencies import (
    PRINCIPAL_STATE,
    get_audit_trail,
    get_correlation_id,
)
from users_api.domain.audit import AuditAction, AuditCategory, AuditEvent
from users_api.domain.permissions import Principal

ROUTE_RESOURCE = "route"

logger = logging.getLogger(__name__)


def record_access_denied(
    request: Request,
    action: AuditAction,
    *,
    required_permission: str | None = None,
) -> None:
    """Grava o acesso negado; uma falha da trilha nao muda a resposta da operacao."""

    principal: Principal | None = getattr(request.state, PRINCIPAL_STATE, None)
    metadata: dict[str, str] = {"method": request.method}
    if required_permission is not None:
        metadata["requiredPermission"] = required_permission

    event = AuditEvent(
        event_id=str(uuid4()),
        action=action,
        resource_type=ROUTE_RESOURCE,
        resource_id=request.url.path,
        user_id=principal.user_id if principal is not None else None,
        correlation_id=get_correlation_id(request.headers.get(CORRELATION_ID_HEADER)),
        success=False,
        category=AuditCategory.SECURITY,
        metadata=metadata,
    )
    # Respeita a trilha que os testes injetam pelas dependencias do FastAPI.
    audit_trail = request.app.dependency_overrides.get(get_audit_trail, get_audit_trail)()

    try:
        audit_trail.record(event)
    except Exception:
        logger.warning("Falha ao registrar o acesso negado.", exc_info=True)
