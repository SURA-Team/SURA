"""Contrato da situacao da propriedade so Ativa e Inativa (SPEC-005, historia 1; ADR-037).

O cadastro nasce `active`, sem `status` no corpo; `status` no cadastro ou na edicao e
campo desconhecido, recusado com HTTP 400 `VALIDATION_ERROR` (ADR-011), e nenhuma
resposta traz `implementation`.
"""

from __future__ import annotations

import pytest
from property_contract_support import (
    ContractContext,
    property_body,
    property_update_body,
)

PROPERTIES_URL = "/api/v1/properties"


def _body_without_status(**overrides: object) -> dict[str, object]:
    """Corpo do cadastro; `status` so entra quando o teste o informa."""

    body = property_body()
    body.pop("status", None)
    body.update(overrides)
    return body


def _update_body_without_status(**overrides: object) -> dict[str, object]:
    body = property_update_body()
    body.pop("status", None)
    body.update(overrides)
    return body


def _create(api: ContractContext, **overrides: object) -> dict[str, object]:
    response = api.client.post(
        PROPERTIES_URL, json=_body_without_status(**overrides), headers=api.headers()
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


# Cenario 1: o cadastro nasce Ativa, sem escolher a situacao.


def test_CadastroSemStatusCriaPropriedadeAtiva(api: ContractContext) -> None:
    created = _create(api)

    assert created["status"] == "active"
    assert api.repository.get_by_id(created["id"]).status.value == "active"


# Cenario 2: a situacao informada e recusada como dado invalido, e nada e gravado.


@pytest.mark.parametrize("status", ["active", "implementation", "inactive"])
def test_CadastroComStatusRetorna400ENaoGrava(api: ContractContext, status: str) -> None:
    response = api.client.post(
        PROPERTIES_URL, json=_body_without_status(status=status), headers=api.headers()
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert api.repository.get_by_document("46905193000120") is None
    assert api.audit.list_events() == []


@pytest.mark.parametrize("status", ["active", "implementation", "inactive"])
def test_EdicaoComStatusRetorna400ENaoGrava(api: ContractContext, status: str) -> None:
    created = _create(api)
    version_before = api.repository.get_by_id(created["id"]).version
    events_before = len(api.audit.list_events())

    response = api.client.put(
        f"{PROPERTIES_URL}/{created['id']}",
        json=_update_body_without_status(name="Outro nome", status=status),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    stored = api.repository.get_by_id(created["id"])
    assert stored.version == version_before
    assert stored.data.name == "Rede Andrade Curitiba"
    assert len(api.audit.list_events()) == events_before


def test_EdicaoSemStatusPreservaASituacao(api: ContractContext) -> None:
    created = _create(api)

    response = api.client.put(
        f"{PROPERTIES_URL}/{created['id']}",
        json=_update_body_without_status(name="Outro nome"),
        headers=api.headers(),
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["status"] == "active"


# Cenario 5: nenhuma resposta traz `implementation`.


def test_NenhumaRespostaTrazImplementation(api: ContractContext) -> None:
    created = _create(api)
    property_id = created["id"]

    responses = [
        api.client.get(PROPERTIES_URL, headers=api.headers()),
        api.client.get(f"{PROPERTIES_URL}/{property_id}", headers=api.headers()),
        api.client.put(
            f"{PROPERTIES_URL}/{property_id}",
            json=_update_body_without_status(name="Outro nome"),
            headers=api.headers(),
        ),
    ]

    assert "implementation" not in str(created)
    for response in responses:
        assert response.status_code == 200, response.text
        assert "implementation" not in response.text


def test_FiltroDeSituacaoRecusaImplementation(api: ContractContext) -> None:
    response = api.client.get(
        PROPERTIES_URL, params={"status": "implementation"}, headers=api.headers()
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
