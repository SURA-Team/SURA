"""O log de acesso do org-api nao grava o texto buscado em `listPropertyManagers`
(contrato de Usuarios, `listPropertyManagerCandidates`; TASK-ORG-020)."""

from __future__ import annotations

import logging

from sura_common.logging import QueryValueRedactingFilter

import org_api.main  # noqa: F401  # instala o filtro ao importar o app


def test_AppInstalaOFiltroNoLogDeAcesso() -> None:
    logger = logging.getLogger("uvicorn.access")

    assert any(isinstance(item, QueryValueRedactingFilter) for item in logger.filters)


def test_LogDeAcessoDaBuscaDeResponsaveisOmiteOTexto() -> None:
    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        (
            "127.0.0.1:5000",
            "GET",
            "/api/v1/properties/managers?query=ana.prado%40exemplo.com&limit=8",
            "1.1",
            200,
        ),
        None,
    )

    for item in logging.getLogger("uvicorn.access").filters:
        item.filter(record)

    message = record.getMessage()
    assert "exemplo.com" not in message
    assert "ana.prado" not in message
    assert "/api/v1/properties/managers?query=***&limit=***" in message
