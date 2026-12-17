"""Comando de registro do catalogo de permissoes no Servico de Usuarios (SPEC-022, T022; ADR-007 e ADR-030)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from chat_moderation import (
    MESSAGES_MODERATE,
    MESSAGES_MODERATE_DESCRIPTION,
    requires_moderation,
)
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError

from chat_api.domain.permissions import (
    PERMISSION_ALLOWED_SCOPES,
    PERMISSION_CATALOG,
    PERMISSION_DESCRIPTIONS,
)
from chat_api.jobs import register_permission_catalog as command
from chat_api.settings import ChatSettings

Handler = Callable[[httpx.Request], httpx.Response]


def _http(handler: Handler) -> httpx.Client:
    return httpx.Client(base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler))


def _registered(registered: int, discontinued: list[str] | None = None) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "success": True,
            "data": {
                "service": "chat",
                "registered": registered,
                "discontinued": discontinued or [],
            },
        },
    )


def test_PayloadTrazOCatalogoCompletoComDescricaoESemEscopo() -> None:
    payload = command.catalog_payload()

    assert [item["code"] for item in payload["permissions"]] == list(PERMISSION_CATALOG)
    assert all(item["allowedScopes"] == [] for item in payload["permissions"])
    assert all(
        item["description"] == PERMISSION_DESCRIPTIONS[item["code"]]
        for item in payload["permissions"]
    )
    assert {item["code"] for item in payload["permissions"]} == {
        "chat.generalChannel.publish",
        "chat.channels.create",
        "chat.channels.manage",
        "chat.restrictedProfile.apply",
        "chat.restrictedProfiles.contact",
        "chat.messages.moderate",
    }


def test_DescricaoDeChannelsManageIncluiFixarMensagens() -> None:
    # SPEC-034, T003: chat.channels.manage tambem fixa e desafixa mensagens em
    # qualquer canal (DEC-008 q2, ADR-063).
    payload = command.catalog_payload()
    manage = next(
        item for item in payload["permissions"] if item["code"] == "chat.channels.manage"
    )

    assert manage["description"] == (
        "Gerenciar participantes e quem publica em qualquer canal do Chat criado manualmente"
        ", e fixar e desafixar mensagens em qualquer canal"
    )


def test_RegistraComPutNoCatalogoDoChat() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _registered(len(PERMISSION_CATALOG))

    registration = command.register_catalog(_http(handler), "corr-catalogo")

    assert registration == command.CatalogRegistration(len(PERMISSION_CATALOG), ())
    [request] = seen
    assert request.method == "PUT"
    assert request.url.path == "/api/v1/permission-catalogs/chat"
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
    logger = logging.getLogger("tests.chat_api.permission_catalog")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    monkeypatch.setattr(command, "json_stdout_logger", lambda name: logger)
    return handler


def test_MainTerminaComZeroEInformaORegistro(records: _Records) -> None:
    exit_code = command.main(
        settings=ChatSettings(sura_env="test"),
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

    exit_code = command.main(settings=ChatSettings(sura_env="test"), client=_http(handler))

    assert exit_code != 0
    [record] = records.lines
    assert record["level"] == "ERROR"
    assert record["reason"] == "ConnectError"


# Token de servico (ADR-031; SPEC-022, T086)


def _tokens(error: ServiceTokenUnavailableError | None = None) -> ServiceTokenProvider:
    def request_token(body: Any, correlation_id: str | None) -> Any:
        if error is not None:
            raise error
        assert body["audience"] == "usuarios"
        return {"data": {"serviceToken": "token-do-chat", "expiresIn": 900}}

    return ServiceTokenProvider(
        service_id="chat",
        service_secret="segredo-do-chat-de-teste-com-mais-de-32-caracteres",
        request_token=request_token,
    )


def test_ComProvedorORegistroLevaOTokenDeServicoParaUsuarios() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _registered(len(PERMISSION_CATALOG))

    command.register_catalog(_http(handler), "corr", service_tokens=_tokens())

    assert seen[0].headers["Authorization"] == "Bearer token-do-chat"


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
        settings=ChatSettings(sura_env="test"),
        client=_http(handler),
        service_tokens=_tokens(ServiceTokenUnavailableError(status_code=401)),
    )

    assert exit_code != 0
    assert seen == []
    [record] = records.lines
    assert record["reason"] == "service_token_unavailable"
    assert record["statusCode"] == 401


# Permissao de moderacao (SPEC-031, T066; pesquisa R9; ADR-063, item 1). Espera a T067.


@requires_moderation
def test_CatalogoTemAPermissaoDeModeracaoSemEscopoComADescricaoDoModeloDeDados() -> None:
    assert MESSAGES_MODERATE in PERMISSION_CATALOG
    assert PERMISSION_DESCRIPTIONS[MESSAGES_MODERATE] == MESSAGES_MODERATE_DESCRIPTION
    assert PERMISSION_ALLOWED_SCOPES[MESSAGES_MODERATE] == ()
    [item] = [
        item
        for item in command.catalog_payload()["permissions"]
        if item["code"] == MESSAGES_MODERATE
    ]
    assert item == {
        "code": MESSAGES_MODERATE,
        "description": MESSAGES_MODERATE_DESCRIPTION,
        "allowedScopes": [],
    }

