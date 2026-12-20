"""Situacao "Todas" (`status=all`) em `listProperties` (SPEC-019, historia 1; DEC-012).

Casos L1, L3 a L7 de `specs/019-opcoes-de-filtro-do-servidor/contracts/casos-de-teste-das-opcoes.md`.
"""

from __future__ import annotations

from typing import Any

import pytest
from property_contract_support import WITHOUT_PROPERTY_READ_TOKEN, ContractContext

PROPERTIES_URL = "/api/v1/properties"

# CNPJs com digito verificador valido, um por propriedade criada (SPEC-021).
_CNPJS = ["00000000000191", "00000000000272", "00000000000353", "00000000000434", "00000000000515"]


def _inactivate(api: ContractContext, property_id: str) -> None:
    response = api.client.post(f"{PROPERTIES_URL}/{property_id}/inactivate", headers=api.headers())
    assert response.status_code == 200, response.text


def _seed(api: ContractContext) -> None:
    """Tres ativas e duas inativas, em nomes fora da ordem de criacao."""

    names = ["Hotel Eco", "Hotel Alfa", "Hotel Delta", "Hotel Bravo", "Hotel Charlie"]
    created = [api.create(name=name, document=cnpj) for name, cnpj in zip(names, _CNPJS, strict=True)]
    _inactivate(api, created[1]["id"])  # Hotel Alfa
    _inactivate(api, created[3]["id"])  # Hotel Bravo


def _get(api: ContractContext, query: str = "", token: str | None = None):
    headers = api.headers(token) if token else api.headers()
    return api.client.get(f"{PROPERTIES_URL}{query}", headers=headers)


def _data(response) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    return response.json()["data"]


def _names(data: dict[str, Any]) -> list[str]:
    return [item["name"] for item in data["items"]]


# H1.1, L1 e SC-001: "Todas" traz todas as situacoes, com o total real.


def test_StatusAllTrazAtivasEInativasComTotalReal(api: ContractContext) -> None:
    _seed(api)

    data = _data(_get(api, "?status=all&pageSize=2"))

    assert _names(data) == ["Hotel Alfa", "Hotel Bravo"]
    assert data["pagination"]["totalItems"] == 5
    assert data["pagination"]["totalPages"] == 3
    assert {item["status"] for item in data["items"]} == {"inactive"}


def test_StatusAllMantemOrdemETotalEntreAsPaginas(api: ContractContext) -> None:
    _seed(api)

    names: list[str] = []
    for page in (1, 2, 3):
        data = _data(_get(api, f"?status=all&pageSize=2&page={page}"))
        assert data["pagination"]["totalItems"] == 5
        names.extend(_names(data))

    assert names == ["Hotel Alfa", "Hotel Bravo", "Hotel Charlie", "Hotel Delta", "Hotel Eco"]


# H1.3, L3 e L4: "Ativas" e "Inativas" trazem so a situacao pedida.


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("active", ["Hotel Charlie", "Hotel Delta", "Hotel Eco"]),
        ("inactive", ["Hotel Alfa", "Hotel Bravo"]),
    ],
)
def test_UmaSituacaoPorVez(api: ContractContext, status: str, expected: list[str]) -> None:
    _seed(api)

    data = _data(_get(api, f"?status={status}"))

    assert _names(data) == expected
    assert {item["status"] for item in data["items"]} == {status}
    assert data["pagination"]["totalItems"] == len(expected)


# H1.4 e L5: sem `status`, o comportamento atual (inativas fora).


def test_SemStatusAsInativasFicamDeFora(api: ContractContext) -> None:
    _seed(api)

    data = _data(_get(api))

    assert _names(data) == ["Hotel Charlie", "Hotel Delta", "Hotel Eco"]
    assert data["pagination"]["totalItems"] == 3


# H1.5 e L6: valor desconhecido, `implementation` ou repetido e recusado, sem ecoar o valor.


@pytest.mark.parametrize(
    "query",
    [
        "?status=implementation",
        "?status=todas",
        "?status=ALL",
        "?status=",
        "?status=active&status=inactive",
        "?status=all&status=all",
    ],
)
def test_StatusInvalidoOuRepetidoRetorna400(api: ContractContext, query: str) -> None:
    _seed(api)

    response = _get(api, query)

    assert response.status_code == 400, response.text
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    text = response.text
    assert "implementation" not in text
    assert "todas" not in text
    assert "repeated" not in text


def test_OutroParametroRepetidoTambemERecusado(api: ContractContext) -> None:
    _seed(api)

    response = _get(api, "?page=1&page=2")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# H1.7 e L7: sem a permissao de leitura, 403, tambem com "Todas".


def test_SemPermissaoDeLeituraRetorna403(api: ContractContext) -> None:
    _seed(api)

    response = _get(api, "?status=all", token=WITHOUT_PROPERTY_READ_TOKEN)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
