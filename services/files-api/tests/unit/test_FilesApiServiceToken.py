"""Provedor do token de servico do files-api (ADR-031, TASK-USER-034)."""

from __future__ import annotations

import json

import httpx

from files_api.api.internal_auth import SERVICE_IDENTIFIER
from files_api.infrastructure.clients.service_token import (
    SERVICE_ID,
    build_service_token_provider,
)
from files_api.settings import FilesSettings


def test_OIdentificadorDoServicoEOMesmoDaRotaInterna() -> None:
    assert SERVICE_ID == SERVICE_IDENTIFIER == "arquivos"


def test_SemSegredoNaoHaProvedor() -> None:
    assert build_service_token_provider(FilesSettings(sura_env="test")) is None


def test_ComSegredoOProvedorPedeOTokenParaOServicoDeArquivos() -> None:
    bodies: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200, json={"data": {"serviceToken": "token-de-arquivos", "expiresIn": 300}}
        )

    provider = build_service_token_provider(
        FilesSettings(sura_env="test", service_client_secret="segredo-de-teste"),
        transport=httpx.MockTransport(handler),
    )

    assert provider is not None
    assert provider.token_for("usuarios") == "token-de-arquivos"
    assert bodies == [
        {"serviceId": "arquivos", "serviceSecret": "segredo-de-teste", "audience": "usuarios"}
    ]
