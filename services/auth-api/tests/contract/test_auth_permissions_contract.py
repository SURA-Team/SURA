"""`getCurrentUserPermissions` e `invalidateAuthorizationCache` (TASK-AUTH-018).

Contrato de Autenticacao e Acessos, ADR-007, ADR-009 e ADR-019. O Servico de Usuarios
e simulado; o cache e o de memoria, com o mesmo comportamento do Redis.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from auth_api.api.dependencies import get_auth_settings, get_authorization_service
from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.ports.authorization import (
    PERMISSION_SCOPES,
    AuthorizationCacheUnavailableError,
    AuthorizationSourceUnavailableError,
    CachedAuthorization,
    Permission,
    UserAuthorization,
    UserNotAuthorizableError,
)
from auth_api.infrastructure.repositories import InMemoryAuthorizationCache
from auth_api.main import app

PERMISSIONS_PATH = "/api/v1/auth/me/permissions"
INVALIDATIONS_PATH = "/api/v1/auth/authorization-cache/invalidations"


class ContractAuthorizationSource:
    """Servico de Usuarios simulado, com as permissoes de cada usuario editaveis."""

    def __init__(self) -> None:
        self.permissions: dict[str, tuple[Permission, ...]] = {}
        self.calls: list[str] = []
        self.error: Exception | None = None

    def get_authorization(
        self,
        user_id: str,
        correlation_id: str | None = None,
        access_token: str | None = None,
    ) -> UserAuthorization:
        del correlation_id, access_token
        self.calls.append(user_id)

        if self.error is not None:
            raise self.error

        return UserAuthorization(
            user_id=user_id,
            roles=("gerente-de-hotel",),
            permissions=self.permissions.get(
                user_id,
                (
                    Permission(code="structures.properties.read"),
                    Permission(code="structures.properties.update", scope="property"),
                ),
            ),
        )


class SwitchableCache(InMemoryAuthorizationCache):
    """Cache em memoria que pode ficar indisponivel, como o Redis fora do ar."""

    def __init__(self) -> None:
        super().__init__()
        self.down = False

    def read(self, user_id: str) -> CachedAuthorization:
        if self.down:
            raise AuthorizationCacheUnavailableError
        return super().read(user_id)

    def invalidate_users(self, user_ids: tuple[str, ...]) -> None:
        if self.down:
            raise AuthorizationCacheUnavailableError
        super().invalidate_users(user_ids)

    def invalidate_all(self) -> None:
        if self.down:
            raise AuthorizationCacheUnavailableError
        super().invalidate_all()


@pytest.fixture
def authz(auth_http_context):
    source = ContractAuthorizationSource()
    cache = SwitchableCache()
    service = AuthorizationService(source, cache)
    app.dependency_overrides[get_authorization_service] = lambda: service

    return source, cache


def _bearer(auth_http_context) -> dict[str, str]:
    return {"Authorization": f"Bearer {auth_http_context.login()['accessToken']}"}


def _permissions(auth_http_context, headers: dict[str, str]):
    return auth_http_context.Client.get(PERMISSIONS_PATH, headers=headers)


def test_PermissoesNoEnvelopeComCodigoEEscopo(auth_http_context, authz) -> None:
    response = _permissions(auth_http_context, _bearer(auth_http_context))

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "permissions": [
                {"code": "structures.properties.read"},
                {"code": "structures.properties.update", "scope": "property"},
            ]
        },
    }
    for item in response.json()["data"]["permissions"]:
        assert item.get("scope") is None or item["scope"] in PERMISSION_SCOPES


def test_SemTokenRetorna401(auth_http_context, authz) -> None:
    response = auth_http_context.Client.get(PERMISSIONS_PATH)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_SegundaConsultaUsaOCache(auth_http_context, authz) -> None:
    source, _ = authz
    headers = _bearer(auth_http_context)

    _permissions(auth_http_context, headers)
    _permissions(auth_http_context, headers)

    assert source.calls == [auth_http_context.User.user_id]


def test_InvalidacaoPorUsuarioRefleteNaConsultaSeguinte(auth_http_context, authz) -> None:
    source, _ = authz
    user_id = auth_http_context.User.user_id
    headers = _bearer(auth_http_context)
    _permissions(auth_http_context, headers)
    source.permissions[user_id] = (Permission(code="structures.properties.read"),)

    invalidation = auth_http_context.Client.post(INVALIDATIONS_PATH, json={"userIds": [user_id]})
    response = _permissions(auth_http_context, headers)

    assert invalidation.status_code == 204
    assert invalidation.content == b""
    assert response.json()["data"]["permissions"] == [{"code": "structures.properties.read"}]
    assert len(source.calls) == 2


def test_InvalidacaoDeTodosRefleteNaConsultaSeguinte(auth_http_context, authz) -> None:
    source, _ = authz
    headers = _bearer(auth_http_context)
    _permissions(auth_http_context, headers)

    invalidation = auth_http_context.Client.post(INVALIDATIONS_PATH, json={"all": True})
    _permissions(auth_http_context, headers)

    assert invalidation.status_code == 204
    assert len(source.calls) == 2


def test_InvalidacaoEhIdempotente(auth_http_context, authz) -> None:
    for _ in range(2):
        response = auth_http_context.Client.post(INVALIDATIONS_PATH, json={"userIds": ["sem-cache"]})
        assert response.status_code == 204


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"userIds": ["user-1"], "all": True},
        {"userIds": []},
        {"userIds": ["user-1", "user-1"]},
        {"all": False},
        {"userIds": ["user-1"], "outro": 1},
        {"userIds": [f"user-{i}" for i in range(1001)]},
    ],
    ids=["vazio", "os-dois", "lista-vazia", "repetido", "all-falso", "campo-desconhecido", "mais-de-1000"],
)
def test_CorpoInvalidoDaInvalidacaoERecusado(auth_http_context, authz, body: dict) -> None:
    response = auth_http_context.Client.post(INVALIDATIONS_PATH, json=body)

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_ServicoDeUsuariosIndisponivelRetorna503(auth_http_context, authz) -> None:
    source, _ = authz
    source.error = AuthorizationSourceUnavailableError()

    response = _permissions(auth_http_context, _bearer(auth_http_context))

    assert response.status_code == 503
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert body["error"]["message"] == "Servico temporariamente indisponivel."


def test_RedisIndisponivelRetorna503SemConsultarAFonte(auth_http_context, authz) -> None:
    source, cache = authz
    headers = _bearer(auth_http_context)
    cache.down = True

    response = _permissions(auth_http_context, headers)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert source.calls == []


def test_RedisIndisponivelNaInvalidacaoRetorna503(auth_http_context, authz) -> None:
    _, cache = authz
    cache.down = True

    response = auth_http_context.Client.post(INVALIDATIONS_PATH, json={"all": True})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_UsuarioSemAcessoNoServicoDeUsuariosRetorna401(auth_http_context, authz) -> None:
    source, _ = authz
    source.error = UserNotAuthorizableError()

    response = _permissions(auth_http_context, _bearer(auth_http_context))

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_InvalidacaoForaDeLocalETesteSemTokenDeServicoRetorna401(auth_http_context, authz) -> None:
    # SPEC-004 (ADR-031): a rota existe fora de local e test e exige o token de servico.
    settings = replace(app.dependency_overrides[get_auth_settings](), sura_env="production")
    app.dependency_overrides[get_auth_settings] = lambda: settings

    response = auth_http_context.Client.post(INVALIDATIONS_PATH, json={"all": True})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_AccessTokenNaoTrazClaimDePermissao(auth_http_context) -> None:
    access_token = auth_http_context.login()["accessToken"]
    payload = auth_http_context.TokenService.validate_access_token(
        access_token,
        current_time=auth_http_context.Clock.CurrentTime,
    )

    assert payload is not None
    assert "roles" in payload
    assert not any("permission" in claim.lower() for claim in payload)
