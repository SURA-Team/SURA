"""O log de acesso nao grava o e-mail da consulta (contrato de Usuarios)."""

from __future__ import annotations

import logging

from users_api.infrastructure.access_log import (
    QueryValueRedactingFilter,
    redact_query_values,
)


def test_OmiteOsValoresEMantemOsNomesDosParametros() -> None:
    redacted = redact_query_values("/api/v1/users/identity?email=adriana.almeida%40exemplo.com&x=1")

    assert redacted == "/api/v1/users/identity?email=***&x=***"


def test_OmiteOTextoBuscadoNosCandidatosAResponsavel() -> None:
    # `query` pode ter nome ou e-mail (listPropertyManagerCandidates, TASK-USER-011).
    redacted = redact_query_values(
        "/api/v1/users/property-manager-candidates?query=Ana%20Prado&limit=8"
    )

    assert redacted == "/api/v1/users/property-manager-candidates?query=***&limit=***"


def test_CaminhoSemQueryFicaIgual() -> None:
    assert redact_query_values("/api/v1/users/user-1/identity") == "/api/v1/users/user-1/identity"


def test_FiltroAgeSobreORegistroDoUvicorn() -> None:
    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:5000", "GET", "/api/v1/users/identity?email=a%40exemplo.com", "1.1", 200),
        None,
    )

    assert QueryValueRedactingFilter().filter(record) is True
    assert "exemplo.com" not in record.getMessage()
    assert "email=***" in record.getMessage()
