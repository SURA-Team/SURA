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


def test_get_or_create_correlation_id_aceita_os_formatos_em_uso() -> None:
    for value in ("req-001", "0b6f5e0e-8f1f-4a52-9d0e-5c2f8f1f2a3b", "trace:abc.DEF_1", "a" * 128):
        assert get_or_create_correlation_id(value) == value


def test_get_or_create_correlation_id_substitui_valor_fora_do_tamanho_ou_do_formato() -> None:
    for value in ("a" * 129, "com espaco", "linha\nnova", 'aspas"', "acentuação", "a;b", "{json}"):
        correlation_id = get_or_create_correlation_id(value)

        assert correlation_id != value
        assert str(UUID(correlation_id)) == correlation_id
