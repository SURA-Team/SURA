from __future__ import annotations

import logging

from sura_common.logging import (
    QueryValueRedactingFilter,
    install_access_log_filter,
    redact_query_values,
)
from sura_common.logging.access_log import ACCESS_LOGGER_NAME


def test_OmiteOsValoresEMantemOsNomesDosParametros() -> None:
    redacted = redact_query_values("/api/v1/properties/managers?query=ana%40exemplo.com&limit=8")

    assert redacted == "/api/v1/properties/managers?query=***&limit=***"


def test_ParametroSemValorTambemEOmitido() -> None:
    assert redact_query_values("/api/v1/properties/managers?query=") == (
        "/api/v1/properties/managers?query=***"
    )


def test_CaminhoSemQueryFicaIgual() -> None:
    assert redact_query_values("/api/v1/properties/p-1") == "/api/v1/properties/p-1"


def test_FiltroAgeSobreORegistroDoUvicorn() -> None:
    record = logging.LogRecord(
        ACCESS_LOGGER_NAME,
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:5000", "GET", "/api/v1/properties/managers?query=Ana%20Prado", "1.1", 200),
        None,
    )

    assert QueryValueRedactingFilter().filter(record) is True
    assert "Ana" not in record.getMessage()
    assert "query=***" in record.getMessage()


def test_InstalacaoNaoDuplicaOFiltro() -> None:
    logger = logging.getLogger(ACCESS_LOGGER_NAME)
    before = [item for item in logger.filters if isinstance(item, QueryValueRedactingFilter)]

    install_access_log_filter()
    install_access_log_filter()

    after = [item for item in logger.filters if isinstance(item, QueryValueRedactingFilter)]
    assert len(after) == max(len(before), 1)
