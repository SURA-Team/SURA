"""Comando de registro do catalogo de permissoes no Servico de Usuarios (TASK-ARQ-006)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from sura_common.service_auth import ServiceTokenUnavailableError

from files_api import register_permission_catalog as command
from files_api.domain.permissions import PERMISSION_CATALOG, PERMISSION_DESCRIPTIONS
from files_api.settings import FilesSettings, load_files_settings

Handler = Callable[[httpx.Request], httpx.Response]


def _http(handler: Handler) -> httpx.Client:
    return httpx.Client(base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler))


def _registered(registered: int, discontinued: list[str] | None = None) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "success": True,
            "data": {
                "service": "files",
                "registered": registered,
                "discontinued": discontinued or [],
            },
        },
    )


def test_PayloadTrazAsQuatroPermissoesComDescricaoESemEscopo() -> None:
    # SPEC-001: o anexo do Chat tem permissao propria de criacao (ADR-054, item 3).
    # SPEC-002: `files.folders.readAll` vai com `includedInAdmin: false`, e as demais com o
    # padrao verdadeiro (ADR-054, item 5; pesquisa, R3).
    payload = command.catalog_payload()

    def item(code: str, included_in_admin: bool = True) -> dict:
        return {
            "code": code,
            "description": PERMISSION_DESCRIPTIONS[code],
            "allowedScopes": [],
            "includedInAdmin": included_in_admin,
        }

    assert payload == {
        "permissions": [
            item("files.files.create"),
            item("files.files.read"),
            item("files.chatAttachments.create"),
            item("files.folders.readAll", included_in_admin=False),
        ]
    }
    assert all(item["description"] for item in payload["permissions"])


def test_PayloadNaoMudaEntreExecucoes() -> None:
    assert command.catalog_payload() == command.catalog_payload()


def test_RegistraComPutNoCatalogoDeFiles() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _registered(len(PERMISSION_CATALOG))

    registration = command.register_catalog(_http(handler), "corr-catalogo")

    assert registration == command.CatalogRegistration(len(PERMISSION_CATALOG), ())
    [request] = seen
    assert request.method == "PUT"
    assert request.url.path == "/api/v1/permission-catalogs/files"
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
        return _registered(2)

    assert command.register_catalog(_http(handler), "corr").registered == 2
    assert len(attempts) == 2


def test_NaoRepeteRecusa4xx() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(400, json={"success": False})

    with pytest.raises(command.CatalogRegistrationError) as error:
        command.register_catalog(_http(handler), "corr")

    assert error.value.status_code == 400
    assert len(attempts) == 1


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(400, json={"success": False}),
        httpx.Response(503),
        httpx.Response(200, json={"success": True}),
        httpx.Response(200, content=b"nao e json"),
        httpx.Response(200, json={"success": True, "data": {"registered": "2", "discontinued": []}}),
        httpx.Response(200, json={"success": True, "data": {"registered": 2, "discontinued": [1]}}),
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
    logger = logging.getLogger("tests.files_api.permission_catalog")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    monkeypatch.setattr(command, "json_stdout_logger", lambda name: logger)
    return handler


def test_MainTerminaComZeroEInformaORegistro(records: _Records) -> None:
    exit_code = command.main(
        settings=FilesSettings(sura_env="test"),
        client=_http(lambda request: _registered(len(PERMISSION_CATALOG))),
    )

    assert exit_code == 0
    [record] = records.lines
    assert record["level"] == "INFO"
    assert record["service"] == "files-api"
    assert record["catalogService"] == "files"
    assert record["registered"] == len(PERMISSION_CATALOG)
    assert record["discontinued"] == []
    assert record["permissionsCount"] == len(PERMISSION_CATALOG)


def test_MainDuasVezesNaoDescontinuaNada(records: _Records) -> None:
    catalogs: list[Any] = []

    def handler(request: httpx.Request) -> httpx.Response:
        catalogs.append(json.loads(request.content))
        return _registered(len(PERMISSION_CATALOG))

    settings = FilesSettings(sura_env="test")
    assert command.main(settings=settings, client=_http(handler)) == 0
    assert command.main(settings=settings, client=_http(handler)) == 0

    assert catalogs[0] == catalogs[1]
    assert [record["discontinued"] for record in records.lines] == [[], []]


def test_MainComServicoForaDoArTerminaComCodigo1EOMotivoNoLog(records: _Records) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora do ar", request=request)

    exit_code = command.main(settings=FilesSettings(sura_env="test"), client=_http(handler))

    assert exit_code == 1
    [record] = records.lines
    assert record["level"] == "ERROR"
    assert record["reason"] == "ConnectError"
    assert record["correlationId"]


def test_MainComRecusaInformaOStatusNoLog(records: _Records) -> None:
    exit_code = command.main(
        settings=FilesSettings(sura_env="test"),
        client=_http(lambda request: httpx.Response(400, json={"success": False})),
    )

    assert exit_code == 1
    [record] = records.lines
    assert record["reason"] == "http_status"
    assert record["statusCode"] == 400


def test_ConfiguracaoDoServicoDeUsuarios() -> None:
    defaults = load_files_settings({})
    assert defaults.users_api_base_url == "http://localhost:8020/api/v1"
    assert defaults.users_api_timeout_seconds == 2.0
    assert defaults.users_api_max_retries == 1

    settings = load_files_settings(
        {
            "USERS_API_BASE_URL": "http://users-api:8020/api/v1",
            "USERS_API_TIMEOUT_SECONDS": "5",
            "USERS_API_MAX_RETRIES": "0",
        }
    )
    assert settings.users_api_base_url == "http://users-api:8020/api/v1"
    assert settings.users_api_timeout_seconds == 5.0
    assert settings.users_api_max_retries == 0

    with pytest.raises(ValueError):
        load_files_settings({"USERS_API_TIMEOUT_SECONDS": "0"})


# Token de servico do ADR-031 no registro (TASK-USER-034).
class _Tokens:
    def __init__(self, error: Exception | None = None) -> None:
        self.audiences: list[str] = []
        self._error = error

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        self.audiences.append(audience)
        if self._error is not None:
            raise self._error
        return "token-de-arquivos"


def test_ComProvedorORegistroLevaOTokenDeServicoParaUsuarios() -> None:
    seen: list[httpx.Request] = []
    tokens = _Tokens()

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _registered(len(PERMISSION_CATALOG))

    command.register_catalog(_http(handler), "corr", service_tokens=tokens)  # type: ignore[arg-type]

    assert seen[0].headers["Authorization"] == "Bearer token-de-arquivos"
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
        settings=FilesSettings(sura_env="test"),
        client=_http(handler),
        service_tokens=_Tokens(ServiceTokenUnavailableError(status_code=401)),  # type: ignore[arg-type]
    )

    assert exit_code != 0
    assert seen == []
    [record] = records.lines
    assert record["reason"] == "service_token_unavailable"
    assert record["statusCode"] == 401
