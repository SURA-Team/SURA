"""Token de servico da propria Auth API nas consultas ao Servico de Usuarios (TASK-USER-034).

Pela DEC-118 q1 (Eduardo Kipper, 2026-12-15), a Auth API assina o proprio token com a chave
dos tokens de servico. As duas montagens do cliente do Servico de Usuarios (repositorio de
usuarios e resolucao de permissoes) recebem o mesmo provedor.
"""

from __future__ import annotations

from typing import Any

import pytest
from sura_common.service_auth import ServiceTokenVerifier

from auth_api.api import dependencies
from auth_api.application.password_service import PasswordService
from auth_api.infrastructure.clients.own_service_token import OwnServiceTokenProvider
from auth_api.settings import AuthSettings


def test_OProvedorAssinaComAChaveDosTokensDeServico() -> None:
    settings = AuthSettings(sura_env="test")

    provedor = dependencies._get_or_create_own_service_tokens(settings)
    token = provedor.token_for("usuarios")
    verificador = ServiceTokenVerifier(
        fetch_jwks=dependencies._get_or_create_service_signing_key_set(settings).to_jwks,
        issuer=settings.jwt_issuer,
        audience="usuarios",
    )

    assert isinstance(provedor, OwnServiceTokenProvider)
    assert dependencies._get_or_create_own_service_tokens(settings) is provedor
    assert verificador.verify(token) == "autenticacao-e-acessos"


def test_AsDuasMontagensDoClienteRecebemOProvedor(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = AuthSettings(sura_env="test", authorization_cache_backend="memory")
    recebidos: list[Any] = []

    def montar(settings_: AuthSettings, **kwargs: Any) -> Any:
        recebidos.append(kwargs.get("service_tokens"))
        return object()

    monkeypatch.setattr(dependencies, "build_users_api_user_directory", montar)
    monkeypatch.setattr(dependencies, "get_auth_settings", lambda: settings)
    monkeypatch.setattr(dependencies, "_authorization_service", None)

    dependencies._build_user_repository(settings, PasswordService())
    dependencies.get_authorization_service()

    provedor = dependencies._get_or_create_own_service_tokens(settings)
    assert recebidos == [provedor, provedor]
