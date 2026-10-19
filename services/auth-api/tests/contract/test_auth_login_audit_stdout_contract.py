from __future__ import annotations

import json

from auth_api.domain.audit import AuditEventType
from auth_api.infrastructure.database import Base


def test_LoginBemSucedidoEmiteLinhaJsonDeAuditoriaNaSaidaPadrao(
    auth_http_stdout_audit_context,
) -> None:
    # TASK-AUTH-034: a auditoria vai para a saida padrao, sem tabela no PostgreSQL.
    context, stream = auth_http_stdout_audit_context

    context.login(password="senha-segura")
    context.AuditRepository.close()

    output = stream.getvalue()
    records = [json.loads(line) for line in output.splitlines()]
    login_records = [
        record
        for record in records
        if record["audit"]["eventType"] == AuditEventType.LOGIN_SUCCEEDED.value
    ]

    assert records
    assert all(record["eventType"] == "audit" for record in records)
    assert len(login_records) == 1
    assert login_records[0]["audit"]["userId"] == context.User.user_id
    assert "senha-segura" not in output
    assert "audit_events" not in Base.metadata.tables
