"""Trilha de auditoria emitida como log estruturado na saida do processo.

Conforme o ADR-008 e o ADR-029, a trilha nao fica no PostgreSQL: o servico escreve
cada evento em JSON na saida padrao, e o CloudWatch Logs, com o arquivamento no S3,
recebe essa saida na AWS. No ambiente local existe apenas a saida, conforme o ADR-022.

O registro segue `sura_common.logging` e traz usuario, acao, recurso, resultado, data
e hora e identificador de correlacao (secao 7 do HLD geral). Nunca recebe token, senha
ou outro segredo.
"""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

from sura_common.logging import build_log_record

from org_api.domain.audit import AuditEvent

AUDIT_LOGGER_NAME = "org_api.audit"
SERVICE_NAME = "org-api"
AUDIT_MESSAGE = "Evento de auditoria"


def build_audit_log_record(event: AuditEvent, env: str) -> dict[str, Any]:
    """Monta o registro JSON do evento, com as chaves em camelCase (ADR-010)."""

    return build_log_record(
        level="INFO",
        service=SERVICE_NAME,
        env=env,
        message=AUDIT_MESSAGE,
        eventType="audit",
        auditEventId=event.event_id,
        category=event.category.value,
        action=event.action.value,
        resourceType=event.resource_type,
        resourceId=event.resource_id,
        userId=event.user_id,
        result="success" if event.success else "failure",
        correlationId=event.correlation_id,
        occurredAt=event.created_at.isoformat(),
        metadata=event.metadata or None,
    )


class StructuredLogAuditTrail:
    """Escreve cada evento de auditoria como uma linha JSON na saida padrao."""

    def __init__(self, env: str, logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or _default_logger()

    def record(self, event: AuditEvent) -> None:
        record = build_audit_log_record(event, self._env)
        self._logger.info(json.dumps(record, ensure_ascii=False, default=str))


def _default_logger() -> logging.Logger:
    """Logger proprio da auditoria, independente da configuracao de log da aplicacao.

    O evento nao pode depender do nivel do logger raiz: ele sempre sai, uma linha por
    evento, sem prefixo, para ser lido como JSON.
    """

    logger = logging.getLogger(AUDIT_LOGGER_NAME)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False

    return logger
