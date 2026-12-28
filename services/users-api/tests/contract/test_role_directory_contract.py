"""`listRoleDirectory` do contrato de Usuarios (SPEC-002, T061).

Operacao interna consumida so pelo Servico de Arquivos, com o token de servico do ADR-031,
para montar as opcoes e os nomes de perfil da concessao de acesso as pastas (D1 do plano).
Devolve os perfis sem o `admin` (ADR-054, item 5), ordenados pelo nome, so com `code` e
`name` (`RoleDirectoryEntry`, `additionalProperties: false`).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from users_api.api.dependencies import (
    get_authorization_repository,
    get_permission_resolver,
    get_users_settings,
)
from users_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    SERVICE_IDENTIFIER,
    get_service_token_verifier,
)
from users_api.infrastructure.database import (
    Base,
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.main import app
from users_api.settings import load_users_settings

PATH = "/api/v1/roles/directory"
FILES = "arquivos"
ENTRY_FIELDS = {"code", "name"}
# O `users-api` nao tem um SURA_ENV proprio de homologacao: ela roda como `production`.
PROTECTED_ENVS = ["development", "production"]
ISSUER = ServiceTokenIssuer()
# (codigo, nome, descricao); fora da ordem do nome, para a ordenacao aparecer.
ROLES = [
    ("recepcao", "Recepção", "Atende os hospedes."),
    ("auditoria", "Auditoria", None),
    ("gerente-de-hotel", "Gerente de hotel", None),
    # Mesmo nome: o desempate e pelo codigo, como em `listRoles`.
    ("camareira-b", "Camareira", None),
    ("camareira-a", "Camareira", None),
]
NAME_ORDER = ["auditoria", "camareira-a", "camareira-b", "gerente-de-hotel", "recepcao"]


class ForbiddenResolver:
    """No lugar da Auth API: a rota nao pode consultar a permissao de usuario nenhum."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Any:
        raise AssertionError("listRoleDirectory nao usa credencial de usuario")


@dataclass
class Harness:
    client: TestClient
    factory: sessionmaker[Session]

    def items(self, **kwargs: Any) -> list[dict[str, Any]]:
        response = self.client.get(PATH, **kwargs)
        assert response.status_code == 200, response.text
        body = response.json()
        assert set(body) == {"success", "data"}
        assert body["success"] is True
        assert set(body["data"]) == {"items"}
        return body["data"]["items"]


@pytest.fixture
def harness() -> Iterator[Harness]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        # O `admin` vem da migration; aqui o banco e criado pelos modelos.
        session.add(RoleModel(code="admin", name="Administrador", protected=True))
        session.add_all(
            RoleModel(code=code, name=name, description=description, protected=False)
            for code, name, description in ROLES
        )
        session.add(
            PermissionModel(
                code="users.users.read",
                service="users",
                description="Listar usuarios.",
                allowed_scopes=[],
                discontinued=False,
            )
        )
        session.flush()
        # Perfil com permissao: as permissoes nunca saem na resposta.
        session.add(RolePermissionModel(role_code="recepcao", permission_code="users.users.read"))

    app.dependency_overrides[get_authorization_repository] = (
        lambda: PostgresAuthorizationRepository(factory)
    )
    app.dependency_overrides[get_permission_resolver] = lambda: ForbiddenResolver()
    try:
        yield Harness(TestClient(app), factory)
    finally:
        app.dependency_overrides.clear()


def _use_environment(env: str) -> None:
    # Fora de local e test, o users-api nao sobe sem o segredo do token de servico (T086).
    settings = load_users_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_users_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _bearer(caller: str) -> dict[str, str]:
    token = ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER)
    return {"Authorization": f"Bearer {token}"}


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


# Consumidor e token de servico


def test_consumidor_e_so_o_servico_de_arquivos() -> None:
    # `x-sura-consumidor: [arquivos]` do contrato.
    assert INTERNAL_OPERATION_CONSUMERS["listRoleDirectory"] == {FILES}


@pytest.mark.parametrize("env", PROTECTED_ENVS)
def test_arquivos_com_token_de_servico_e_atendido(harness: Harness, env: str) -> None:
    _use_environment(env)

    items = harness.items(headers=_bearer(FILES))

    assert [item["code"] for item in items] == NAME_ORDER


@pytest.mark.parametrize("env", PROTECTED_ENVS)
def test_sem_token_de_servico_retorna_401(harness: Harness, env: str) -> None:
    _use_environment(env)

    response = harness.client.get(PATH)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


@pytest.mark.parametrize(
    "invalid_token",
    [
        "nao-e-um-jwt",
        ISSUER.issue(caller=FILES, audience="estrutura-organizacional"),
        ISSUER.issue(caller=FILES, audience=SERVICE_IDENTIFIER, exp=1),
        ISSUER.issue(caller=FILES, audience=SERVICE_IDENTIFIER, tokenUse="access"),
        ServiceTokenIssuer().issue(caller=FILES, audience=SERVICE_IDENTIFIER),
    ],
    ids=["malformado", "aud-de-outro-servico", "expirado", "nao-e-de-servico", "chave-desconhecida"],
)
def test_token_de_servico_invalido_retorna_401(harness: Harness, invalid_token: str) -> None:
    _use_environment("production")

    response = harness.client.get(PATH, headers={"Authorization": f"Bearer {invalid_token}"})

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


@pytest.mark.parametrize(
    "caller", ["chat", "estrutura-organizacional", "autenticacao-e-acessos", "usuarios"]
)
def test_outro_consumidor_retorna_403(harness: Harness, caller: str) -> None:
    _use_environment("production")

    response = harness.client.get(PATH, headers=_bearer(caller))

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    assert not _error(response).get("details")
    assert "items" not in response.text


@pytest.mark.parametrize("env", ["local", "test"])
def test_em_local_e_test_o_token_de_servico_nao_e_exigido(harness: Harness, env: str) -> None:
    _use_environment(env)

    assert [item["code"] for item in harness.items()] == NAME_ORDER


# Resposta


def test_lista_os_perfis_sem_o_admin_ordenados_pelo_nome(harness: Harness) -> None:
    items = harness.items(headers=_bearer(FILES))

    assert items == [
        {"code": "auditoria", "name": "Auditoria"},
        {"code": "camareira-a", "name": "Camareira"},
        {"code": "camareira-b", "name": "Camareira"},
        {"code": "gerente-de-hotel", "name": "Gerente de hotel"},
        {"code": "recepcao", "name": "Recepção"},
    ]
    assert "admin" not in {item["code"] for item in items}


def test_cada_item_tem_so_os_campos_de_role_directory_entry(harness: Harness) -> None:
    # Nunca as permissoes, a descricao ou a marcacao `protected`.
    assert all(set(item) == ENTRY_FIELDS for item in harness.items(headers=_bearer(FILES)))


def test_so_com_o_admin_a_lista_vem_vazia(harness: Harness) -> None:
    with harness.factory.begin() as session:
        session.query(RolePermissionModel).delete()
        session.query(RoleModel).filter(RoleModel.code != "admin").delete()

    assert harness.items(headers=_bearer(FILES)) == []


def test_parametro_desconhecido_retorna_400(harness: Harness) -> None:
    response = harness.client.get(PATH, params={"page": "1"}, headers=_bearer(FILES))

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"


def test_rota_nao_e_tratada_como_codigo_de_perfil(harness: Harness) -> None:
    # `directory` casa com o padrao de `RoleCode`; a rota interna vem antes de `getRole`.
    response = harness.client.get(PATH, headers=_bearer(FILES))

    assert response.status_code == 200
    assert "permissions" not in response.text
