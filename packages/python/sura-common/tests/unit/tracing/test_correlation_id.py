from __future__ import annotations

from uuid import UUID

from sura_common.tracing import (
    CORRELATION_ID_HEADER,
    generate_correlation_id,
    get_or_create_correlation_id,
)


def test_generate_correlation_id_retorna_uuid_valido() -> None:
    correlation_id = generate_correlation_id()

    assert str(UUID(correlation_id)) == correlation_id


def test_get_or_create_correlation_id_reaproveita_valor_normalizado() -> None:
    assert get_or_create_correlation_id("  req-001  ") == "req-001"


def test_get_or_create_correlation_id_gera_valor_quando_ausente() -> None:
    correlation_id = get_or_create_correlation_id("   ")

    assert str(UUID(correlation_id)) == correlation_id


def test_correlation_id_header_segue_padrao_http() -> None:
    assert CORRELATION_ID_HEADER == "X-Correlation-ID"
