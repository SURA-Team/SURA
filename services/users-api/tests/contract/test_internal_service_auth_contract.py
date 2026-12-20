"""Token de servico nas operacoes internas do contrato de Usuarios (ADR-031, TASK-USER-034).

O Servico de Arquivos consome `getUserOfficialLink`, `getUserAuthorization` e
`listRoleDirectory` (SPEC-002, T032 e T068).
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from users_api.api.dependencies import (
    get_authorization_repository,
    get_invitation_repository,
    get_official_link_repository,
    get_permission_resolver,
    get_user_link_repository,
    get_users_settings,
)
from users_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    SERVICE_IDENTIFIER,
    build_jwks_fetcher,
    get_service_token_verifier,
    require_internal_consumer,
)
from users_api.application.ports.permission_resolver import AccessTokenRejectedError
from users_api.domain.permissions import Principal
from users_api.infrastructure.database import (
    Base,
    RoleModel,
    UserModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.infrastructure.postgres_invitation_repository import (
    PostgresInvitationRepository,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)
from users_api.main import app
from users_api.settings import load_users_settings

STRUCTURE = "estrutura-organizacional"
AUTH = "autenticacao-e-acessos"
USERS = "usuarios"
FILES = "arquivos"
CHAT = "chat"
TASKS = "gerenciamento-de-tarefas"
NOTIFICATIONS = "notificacoes"
# Servico fora do cadastro da Auth API: unico chamador recusado por `registerPermissionCatalog`,
# que aceita todos os servicos do SURA.
UNREGISTERED = "servico-sem-cadastro"
# O `users-api` nao tem um SURA_ENV proprio de homologacao: ela roda como `production`.
PROTECTED_ENVS = ["development", "production"]
ISSUER = ServiceTokenIssuer()

# Operacao -> requisicao valida o bastante para chegar a autenticacao.
REQUESTS: dict[str, tuple[str, str, dict[str, Any]]] = {
    "listPropertyUserLinks": ("GET", "/api/v1/users/links", {"params": {"propertyId": "p-1"}}),
    "countPropertyUserLinks": (
        "GET",
        "/api/v1/users/link-counts",
        {"params": {"propertyId": "p-1"}},
    ),
    "countSectorUserLinks": (
        "GET",
        "/api/v1/users/sector-link-counts",
        {"params": {"sectorId": "s-1", "propertyId": "p-1"}},
    ),
    "countStructureUserLinks": (
        "GET",
        "/api/v1/users/structure-link-counts",
        {"params": {"sectorId": "s-1"}},
    ),
    "cancelPendingInvitations": (
        "POST",
        "/api/v1/users/invitations/pending-cancellations",
        {
            "json": {
                "operationKey": "op-1",
                "reason": "sector_inactivated",
                "origin": {
                    "operation": "inactivateSector",
                    "resourceType": "sector",
                    "resourceId": "s-1",
                },
                "targets": [{"sectorId": "s-1"}],
            }
        },
    ),
    "listPropertyJobTitles": (
        "GET",
        "/api/v1/users/property-job-titles",
        {"params": {"propertyId": "p-1"}},
    ),
    "listPropertyManagerCandidates": ("GET", "/api/v1/users/property-manager-candidates", {}),
    "lookupUsersByIds": ("GET", "/api/v1/users/lookup", {"params": {"id": "user-1"}}),
    "findUserIdentityByEmail": (
        "GET",
        "/api/v1/users/identity",
        {"params": {"email": "adriana.almeida@exemplo.com"}},
    ),
    "getUserIdentity": ("GET", "/api/v1/users/user-1/identity", {}),
    "getUserOfficialLink": ("GET", "/api/v1/users/user-1/official-link", {}),
    "getUserAuthorization": ("GET", "/api/v1/users/user-1/authorization", {}),
    "listUserDirectory": ("GET", "/api/v1/users/directory", {}),
    "lookupUserDirectory": ("GET", "/api/v1/users/directory/lookup", {"params": {"id": "user-1"}}),
    "countJobTitleUserLinks": (
        "GET",
        "/api/v1/users/job-title-link-counts",
        {"params": {"jobTitleId": "job-title-1"}},
    ),
    "listJobTitleUserPreviews": (
        "GET",
        "/api/v1/users/job-title-user-previews",
        {"params": {"jobTitleId": "job-title-1"}},
    ),
    "listPropertyUserPreviews": (
        "GET",
        "/api/v1/users/property-user-previews",
        {"params": {"propertyId": "property-1"}},
    ),
    "registerPermissionCatalog": (
        "PUT",
        "/api/v1/permission-catalogs/users",
        {"json": {"permissions": []}},
    ),
    "listRoleDirectory": ("GET", "/api/v1/roles/directory", {}),
}
# Operacoes que conferem uma permissao do usuario (`x-sura-permissao`).
USER_PERMISSION_OPERATIONS = [
    "listPropertyUserLinks",
    "countPropertyUserLinks",
    "countSectorUserLinks",
    "countStructureUserLinks",
    "listPropertyJobTitles",
]
OPERATIONS = sorted(REQUESTS)


class RecordingResolver:
    """No lugar da Auth API: todo usuario e valido e nao tem permissao alguma."""

    def __init__(self) -> None:
        self.tokens: list[str] = []

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        self.tokens.append(access_token)
        if access_token == "recusado":
            raise AccessTokenRejectedError

        return Principal(permissions=())


@pytest.fixture
def resolver(client: TestClient) -> RecordingResolver:
    del client
    resolver = RecordingResolver()
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    links = PostgresUserLinkRepository(create_session_factory(engine))
    app.dependency_overrides[get_permission_resolver] = lambda: resolver
    app.dependency_overrides[get_user_link_repository] = lambda: links
    app.dependency_overrides[get_invitation_repository] = lambda: PostgresInvitationRepository(
        create_session_factory(engine)
    )
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        create_session_factory(engine)
    )

    return resolver


def _use_environment(env: str, fetch_jwks: Any = ISSUER.jwks) -> None:
    # Fora de local e test, o users-api nao sobe sem o segredo do token de servico (T086).
    settings = load_users_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    verifier = ServiceTokenVerifier(
        fetch_jwks=fetch_jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_users_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _service_token(caller: str, **overrides: Any) -> str:
    return ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER, **overrides)


def _consumer(operation: str) -> str:
    return min(INTERNAL_OPERATION_CONSUMERS[operation])


def _call(
    client: TestClient,
    operation: str,
    service_token: str | None = None,
    user_token: str | None = None,
) -> Any:
    method, path, kwargs = REQUESTS[operation]
    headers = {}
    if service_token is not None:
        headers["Authorization"] = f"Bearer {service_token}"
    if user_token is not None:
        headers["X-Forwarded-Authorization"] = f"Bearer {user_token}"

    return client.request(method, path, headers=headers, **kwargs)


def _error(response: Any) -> dict[str, Any]:
    return response.json()["error"]


def test_ListaDeConsumidoresEAMesmaDoContratoDeUsuarios() -> None:
    # `x-sura-consumidor` das operacoes de consumo interno do contrato de Usuarios.
    assert INTERNAL_OPERATION_CONSUMERS == {
        "listPropertyUserLinks": {STRUCTURE},
        "countPropertyUserLinks": {STRUCTURE},
        "countSectorUserLinks": {STRUCTURE},
        "countStructureUserLinks": {STRUCTURE},
        "cancelPendingInvitations": {STRUCTURE},
        "listPropertyJobTitles": {STRUCTURE},
        "listPropertyManagerCandidates": {STRUCTURE},
        "lookupUsersByIds": {STRUCTURE, FILES},
        "getUserOfficialLink": {STRUCTURE, FILES},
        "findUserIdentityByEmail": {AUTH},
        "getUserIdentity": {AUTH},
        "getUserAuthorization": {AUTH, FILES},
        "listUserDirectory": {CHAT, TASKS},
        # O Servico de Notificacoes so consulta o diretorio por identificador (SPEC-040).
        "lookupUserDirectory": {CHAT, TASKS, NOTIFICATIONS},
        # Contagens e previas das telas de Estrutura (SPEC-011).
        "countJobTitleUserLinks": {STRUCTURE},
        "listJobTitleUserPreviews": {STRUCTURE},
        "listPropertyUserPreviews": {STRUCTURE},
        # "todos os servicos do SURA, cada um para o proprio prefixo".
        "registerPermissionCatalog": {AUTH, USERS, STRUCTURE, FILES, CHAT, TASKS},
        # SPEC-002: o Servico de Arquivos le os perfis para a concessao de acesso as pastas.
        "listRoleDirectory": {FILES},
    }
    assert set(REQUESTS) == set(INTERNAL_OPERATION_CONSUMERS)


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize("operation", OPERATIONS)
def test_SemCredencialDeServicoRetorna401(
    client: TestClient, resolver: RecordingResolver, env: str, operation: str
) -> None:
    _use_environment(env)

    response = _call(client, operation)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert resolver.tokens == []


@pytest.mark.parametrize(
    "invalid_token",
    [
        "nao-e-um-jwt",
        ISSUER.issue(caller=STRUCTURE, audience="arquivos"),
        ISSUER.issue(caller=STRUCTURE, audience=SERVICE_IDENTIFIER, exp=1),
        ISSUER.issue(caller=STRUCTURE, audience=SERVICE_IDENTIFIER, tokenUse="access"),
        ISSUER.issue(caller=STRUCTURE, audience=SERVICE_IDENTIFIER, iss="outro-emissor"),
        ServiceTokenIssuer().issue(caller=STRUCTURE, audience=SERVICE_IDENTIFIER),
    ],
    ids=[
        "malformado",
        "aud-de-outro-servico",
        "expirado",
        "nao-e-de-servico",
        "outro-emissor",
        "chave-desconhecida",
    ],
)
@pytest.mark.parametrize("operation", OPERATIONS)
def test_CredencialDeServicoInvalidaRetorna401(
    client: TestClient, resolver: RecordingResolver, operation: str, invalid_token: str
) -> None:
    _use_environment("production")

    response = _call(client, operation, service_token=invalid_token, user_token="usuario")

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


@pytest.mark.parametrize("operation", OPERATIONS)
def test_ServicoForaDaListaDeConsumidoresRetorna403(
    client: TestClient, resolver: RecordingResolver, operation: str
) -> None:
    _use_environment("production")
    outsider = next(
        service
        for service in (FILES, AUTH, CHAT, UNREGISTERED)
        if service not in INTERNAL_OPERATION_CONSUMERS[operation]
    )

    response = _call(client, operation, _service_token(outsider), user_token="usuario")

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    # Nao e falta de permissao do usuario: nenhuma permissao e informada.
    assert not _error(response).get("details")


def test_NotificacoesSoConsomeLookupUserDirectory(
    client: TestClient, resolver: RecordingResolver
) -> None:
    _use_environment("production")
    token = _service_token(NOTIFICATIONS)

    # SPEC-040, T013: `notificacoes` so entra em `lookupUserDirectory`.
    assert [
        operation
        for operation, consumers in INTERNAL_OPERATION_CONSUMERS.items()
        if NOTIFICATIONS in consumers
    ] == ["lookupUserDirectory"]
    for operation in OPERATIONS:
        if operation == "lookupUserDirectory":
            continue
        response = _call(client, operation, token, user_token="usuario")
        assert response.status_code == 403, operation
        assert _error(response)["code"] == "FORBIDDEN"
    # Em `lookupUserDirectory`, a autenticacao do servico aceita o token.
    settings = load_users_settings(
        {"SURA_ENV": "production", "SERVICE_CLIENT_SECRET": "segredo-de-teste"}
    )
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    dependency = require_internal_consumer("lookupUserDirectory")
    assert dependency(settings, verifier, f"Bearer {token}") is None


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize("operation", ["findUserIdentityByEmail", "getUserIdentity"])
def test_ComCredencialValidaRespondeEmTodosOsAmbientes(
    client: TestClient, resolver: RecordingResolver, env: str, operation: str
) -> None:
    _use_environment(env)

    response = _call(client, operation, _service_token(AUTH))

    assert response.status_code == 200
    assert response.json()["data"]["id"] == "user-1"
    # Sao chamadas sem usuario: a Auth API nao e consultada.
    assert resolver.tokens == []


@pytest.mark.parametrize("env", PROTECTED_ENVS)
def test_ArquivosComCredencialValidaConsultaVinculoPerfisEDiretorio(
    client: TestClient, resolver: RecordingResolver, env: str
) -> None:
    # SPEC-002 (T032 e T068): o Servico de Arquivos resolve a unidade e os perfis de quem
    # pede e monta as opcoes da concessao, sem credencial de usuario.
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        session.add(RoleModel(code="recepcao", name="Recepção", protected=False))
        session.add(UserModel(id="user-1", email="user-1@exemplo.com", status="active"))
        session.flush()
        session.add(UserRoleModel(user_id="user-1", role_code="recepcao"))
    app.dependency_overrides[get_authorization_repository] = (
        lambda: PostgresAuthorizationRepository(factory)
    )
    app.dependency_overrides[get_official_link_repository] = (
        lambda: PostgresOfficialLinkRepository(factory)
    )
    _use_environment(env)
    token = _service_token(FILES)

    official_link = _call(client, "getUserOfficialLink", token)
    authorization = _call(client, "getUserAuthorization", token)
    directory = _call(client, "listRoleDirectory", token)

    assert official_link.status_code == 200
    assert official_link.json()["data"]["id"] == "user-1"
    assert authorization.status_code == 200
    assert authorization.json()["data"]["roles"] == ["recepcao"]
    assert directory.status_code == 200
    assert directory.json()["data"]["items"] == [{"code": "recepcao", "name": "Recepção"}]
    # Nenhuma das tres confere permissao de usuario.
    assert resolver.tokens == []


@pytest.mark.parametrize("operation", USER_PERMISSION_OPERATIONS)
def test_PermissaoDoUsuarioELidaDeXForwardedAuthorization(
    client: TestClient, resolver: RecordingResolver, operation: str
) -> None:
    _use_environment("production")
    service_token = _service_token(STRUCTURE)

    without_user = _call(client, operation, service_token)
    rejected_user = _call(client, operation, service_token, user_token="recusado")
    without_permission = _call(client, operation, service_token, user_token="sem-permissao")

    assert without_user.status_code == 401
    assert rejected_user.status_code == 401
    # O servico foi aceito, e a permissao conferida e a do usuario do cabecalho novo.
    assert without_permission.status_code == 403
    assert _error(without_permission)["details"]["requiredPermission"]
    assert resolver.tokens == ["recusado", "sem-permissao"]


def test_CancelamentoEmLoteExigeOUsuarioMasNenhumaPermissaoDele(
    client: TestClient, resolver: RecordingResolver
) -> None:
    """SPEC-010, D14: o usuario so identifica o autor; quem autoriza e o servico."""

    _use_environment("production")
    service_token = _service_token(STRUCTURE)

    without_user = _call(client, "cancelPendingInvitations", service_token)
    rejected_user = _call(
        client, "cancelPendingInvitations", service_token, user_token="recusado"
    )
    without_permission = _call(
        client, "cancelPendingInvitations", service_token, user_token="sem-permissao"
    )

    assert without_user.status_code == 401
    assert rejected_user.status_code == 401
    assert without_permission.status_code == 200
    assert without_permission.json()["data"] == {"operationKey": "op-1", "cancelledCount": 0}


@pytest.mark.parametrize("env", ["local", "test"])
def test_EmLocalETestOTokenDeServicoNaoEExigido(
    client: TestClient, resolver: RecordingResolver, env: str
) -> None:
    _use_environment(env)

    assert _call(client, "getUserIdentity").status_code == 200
    # Chamador antigo: access token do usuario em `Authorization`.
    legacy = client.get(
        "/api/v1/users/links",
        params={"propertyId": "p-1"},
        headers={"Authorization": "Bearer usuario-antigo"},
    )
    # Chamador novo: o cabecalho do usuario tem precedencia.
    forwarded = _call(client, "listPropertyUserLinks", "ignorado", user_token="usuario-novo")

    assert legacy.status_code == 403
    assert forwarded.status_code == 403
    assert resolver.tokens == ["usuario-antigo", "usuario-novo"]


def test_JwkSetELidoNoCaminhoDaAuthApiSemDuplicarOPrefixo() -> None:
    # Valor do Compose: `AUTH_API_BASE_URL` ja termina em `/api/v1`.
    settings = load_users_settings(
        {
            "SURA_ENV": "production",
            "AUTH_API_BASE_URL": "http://auth-api:8000/api/v1",
            "SERVICE_CLIENT_SECRET": "segredo-de-teste",
        }
    )
    urls: list[str] = []

    def auth_api(request: httpx.Request) -> httpx.Response:
        urls.append(str(request.url))
        return httpx.Response(200, json={"keys": []})

    fetch_jwks = build_jwks_fetcher(
        settings.auth_api_base_url, 1.0, transport=httpx.MockTransport(auth_api)
    )

    assert fetch_jwks() == {"keys": []}
    assert urls == ["http://auth-api:8000/api/v1/.well-known/jwks.json"]


def test_SemAsChavesDaAuthApiRetorna503(client: TestClient, resolver: RecordingResolver) -> None:
    def unavailable() -> dict[str, Any]:
        raise RuntimeError("auth-api fora")

    _use_environment("production", fetch_jwks=unavailable)

    response = _call(client, "getUserIdentity", _service_token(AUTH))

    assert response.status_code == 503
