from __future__ import annotations

from datetime import datetime

from sura_common.logging import build_log_record


def test_build_log_record_monta_campos_padronizados() -> None:
    record = build_log_record(
        level="info",
        service="auth-api",
        env="development",
        message="Login processado.",
        request_id="req-001",
        trace_id=None,
    )

    datetime.fromisoformat(record["timestamp"])
    assert record["level"] == "INFO"
    assert record["service"] == "auth-api"
    assert record["env"] == "development"
    assert record["message"] == "Login processado."
    assert record["request_id"] == "req-001"
    assert "trace_id" not in record
