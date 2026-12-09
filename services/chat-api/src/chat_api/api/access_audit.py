"""Auditoria do acesso negado (`RN-AUTH-28`, `RN-AUTH-29`).

O 401 e o 403 viram eventos distintos da categoria `security` do ADR-008, gravados pelos
tratadores de erro. O 403 da sessao restrita nao entra: nao e falta de permissao (ADR-026).
Nunca recebem o token.

A falha ao gravar o evento vai para o log JSON, com o identificador de correlacao, e nao
muda a resposta da operacao.
"""

from __future__ import annotations

import json
import logging
from uuid import uuid4

from fastapi import Request
from sura_common.logging import build_log_record

from chat_api.api.dependencies import (
    PRINCIPAL_STATE,
    get_audit_trail,
    get_chat_settings,
    get_correlation_id,
)
from chat_api.domain.audit import AuditAction, AuditCategory, AuditEvent
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.json_logging import json_stdout_logger

ROUTE_RESOURCE = "route"
AUDIT_FAILURE_LOGGER_NAME = "chat_api.access_audit"
SERVICE_NAME = "chat-api"
AUDIT_FAILURE_MESSAGE = "Falha ao registrar o acesso negado"


def audit_failure_logger() -> logging.Logger:
    return json_stdout_logger(AUDIT_FAILURE_LOGGER_NAME)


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
        correlation_id=get_correlation_id(request),
        success=False,
        category=AuditCategory.SECURITY,
        metadata=metadata,
    )
    # Respeita a trilha que os testes injetam pelas dependencias do FastAPI.
    audit_trail = request.app.dependency_overrides.get(get_audit_trail, get_audit_trail)()

    try:
        audit_trail.record(event)
    except Exception as exc:  # noqa: BLE001 - qualquer falha da trilha so vai ao log
        record = build_log_record(
            level="WARNING",
            service=SERVICE_NAME,
            env=get_chat_settings().sura_env,
            message=AUDIT_FAILURE_MESSAGE,
            eventType="audit_failure",
            action=action.value,
            errorType=type(exc).__name__,
            correlationId=event.correlation_id,
        )
        audit_failure_logger().warning(json.dumps(record, ensure_ascii=False))
