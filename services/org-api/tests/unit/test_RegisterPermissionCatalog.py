"""Comando de registro do catalogo de permissoes no Servico de Usuarios (TASK-ORG-020, D6)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from sura_common.service_auth import ServiceTokenUnavailableError

from org_api import register_permission_catalog as command
from org_api.domain.permissions import PERMISSION_CATALOG, PERMISSION_DESCRIPTIONS
from org_api.settings import OrgSettings

Handler = Callable[[httpx.Request], httpx.Response]


def _http(handler: Handler) -> httpx.Client:
    return httpx.Client(base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler))


def _registered(registered: int, discontinued: list[str] | None = None) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "success": True,
            "data": {
                "service": "structures",
                "registered": registered,
                "discontinued": discontinued or [],
            },
        },
    )


def test_PayloadTrazOCatalogoCompletoComDescricaoEEscoposAceitos() -> None:
    payload = command.catalog_payload()

    assert [item["code"] for item in payload["permissions"]] == list(PERMISSION_CATALOG)
    # SPEC-020, modelo de dados: `property` nas quatro; as demais, sem escopo (FR-007).
    assert {
        item["code"]: item["allowedScopes"]
        for item in payload["permissions"]
        if item["allowedScopes"]
    } == {
        "structures.properties.read": ["property"],
        "structures.properties.manage": ["property"],
        "structures.propertySectorManagers.update": ["property"],
        "structures.history.read": ["property"],
    }
    assert len(payload["permissions"]) == 15
    assert all(
        item["description"] == PERMISSION_DESCRIPTIONS[item["code"]]
        for item in payload["permissions"]
    )
    assert "structures.properties.manage" in {item["code"] for item in payload["permissions"]}


def test_RegistraComPutNoCatalogoDeStructures() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _registered(len(PERMISSION_CATALOG))

    registration = command.register_catalog(_http(handler), "corr-catalogo")

    assert registration == command.CatalogRegistration(len(PERMISSION_CATALOG), ())
    [request] = seen
    assert request.method == "PUT"
    assert request.url.path == "/api/v1/permission-catalogs/structures"
    assert request.headers["X-Correlation-ID"] == "corr-catalogo"
    assert "Authorization" not in request.headers
    assert json.loads(request.content) == command.catalog_payload()


@pytest.mark.parametrize("first", [httpx.ConnectError("queda"), httpx.Response(503)])
def test_RepeteUmaVezDepoisDeFalhaDeRedeOuErro5xx(first: Any) -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        if len(attempts) == 1:
            if isinstance(first, Exception):
                raise first
            return first
        return _registered(3)

    assert command.register_catalog(_http(handler), "corr").registered == 3
    assert len(attempts) == 2


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(400, json={"success": False}),
        httpx.Response(503),
        httpx.Response(200, json={"success": True}),
        httpx.Response(200, json={"success": True, "data": {"registered": "13", "discontinued": []}}),
        httpx.Response(200, json={"success": True, "data": {"registered": 13, "discontinued": [1]}}),
    ],
)
def test_RecusaOuRespostaForaDoContratoFalhaORegistro(response: httpx.Response) -> None:
    with pytest.raises(command.CatalogRegistrationError):
        command.register_catalog(_http(lambda request: response), "corr")


class _Records(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[dict[str, Any]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(json.loads(record.getMessage()))


@pytest.fixture
def records(monkeypatch: pytest.MonkeyPatch) -> _Records:
    handler = _Records()
    logger = logging.getLogger("tests.org_api.permission_catalog")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    monkeypatch.setattr(command, "json_stdout_logger", lambda name: logger)
    return handler


def test_MainTerminaComZeroEInformaORegistro(records: _Records) -> None:
    exit_code = command.main(
        settings=OrgSettings(sura_env="test"),
        client=_http(lambda request: _registered(len(PERMISSION_CATALOG))),
    )

    assert exit_code == 0
    [record] = records.lines
    assert record["level"] == "INFO"
    assert record["registered"] == len(PERMISSION_CATALOG)
    assert record["discontinued"] == []
    assert record["permissionsCount"] == len(PERMISSION_CATALOG)


def test_MainComServicoForaDoArTerminaComCodigoDiferenteDeZero(records: _Records) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora do ar", request=request)

    exit_code = command.main(settings=OrgSettings(sura_env="test"), client=_http(handler))

    assert exit_code != 0
    [record] = records.lines
    assert record["level"] == "ERROR"
    assert record["reason"] == "ConnectError"


# Token de servico do ADR-031 no registro (TASK-USER-034).
class _Tokens:
    def __init__(self, error: Exception | None = None) -> None:
        self.audiences: list[str] = []
        self._error = error

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        self.audiences.append(audience)
        if self._error is not None:
            raise self._error
        return "token-da-estrutura"


def test_ComProvedorORegistroLevaOTokenDeServicoParaUsuarios() -> None:
    seen: list[httpx.Request] = []
    tokens = _Tokens()

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _registered(len(PERMISSION_CATALOG))

    command.register_catalog(_http(handler), "corr", service_tokens=tokens)  # type: ignore[arg-type]

    assert seen[0].headers["Authorization"] == "Bearer token-da-estrutura"
    assert tokens.audiences == ["usuarios"]


def test_SemProvedorORegistroSaiSemAuthorization() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _registered(len(PERMISSION_CATALOG))

    command.register_catalog(_http(handler), "corr")

    assert "Authorization" not in seen[0].headers


def test_SemTokenDeServicoORegistroFalhaSemChamarOServicoDeUsuarios(records: _Records) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _registered(len(PERMISSION_CATALOG))

    exit_code = command.main(
        settings=OrgSettings(sura_env="test"),
        client=_http(handler),
        service_tokens=_Tokens(ServiceTokenUnavailableError(status_code=401)),  # type: ignore[arg-type]
    )

    assert exit_code != 0
    assert seen == []
    [record] = records.lines
    assert record["reason"] == "service_token_unavailable"
    assert record["statusCode"] == 401
