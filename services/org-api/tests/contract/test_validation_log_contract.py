"""O log da recusa de CNPJ, CEP e telefone nao leva o valor recebido (SPEC-021, SC-004).

Principio IV da constituicao: o valor recusado nao aparece na resposta (testes de contrato
das historias 1 a 3) nem em nenhum log do servico. Na consulta de empresa, o CNPJ vai na
query string, e o log de acesso do uvicorn troca o valor por `***`.
"""

from __future__ import annotations

import logging

import pytest
from property_contract_support import ContractContext, property_body
from sura_common.logging import install_access_log_filter
from sura_common.logging.access_log import ACCESS_LOGGER_NAME

RECUSADOS = {
    "document": "46.905.193/0001-21",
    "zipCode": "8001A-000",
    "phone": "(20) 99999-8888",
}


@pytest.mark.parametrize(("field", "value"), RECUSADOS.items())
def test_RecusaNaoGravaOValorEmNenhumLog(
    api: ContractContext, caplog: pytest.LogCaptureFixture, field: str, value: str
) -> None:
    caplog.set_level(logging.DEBUG)

    response = api.client.post(
        "/api/v1/properties", json=property_body(**{field: value}), headers=api.headers()
    )

    assert response.status_code == 400
    assert value not in caplog.text
    assert all(value not in repr(record.__dict__) for record in caplog.records)


def test_LogDeAcessoDaConsultaDeEmpresaNaoGravaOCnpj(caplog: pytest.LogCaptureFixture) -> None:
    install_access_log_filter()
    logger = logging.getLogger(ACCESS_LOGGER_NAME)
    caplog.set_level(logging.INFO, logger=ACCESS_LOGGER_NAME)

    logger.info(
        '%s - "%s %s HTTP/%s" %d',
        "127.0.0.1:5000",
        "GET",
        "/api/v1/properties/company-lookup?document=46.905.193%2F0001-21",
        "1.1",
        400,
    )

    assert "46.905.193" not in caplog.text
    assert "document=***" in caplog.text
