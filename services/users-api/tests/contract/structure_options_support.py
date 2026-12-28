"""Massa e dubles das opcoes de propriedade, setor e cargo (SPEC-019, T002).

Segue a massa de `specs/019-opcoes-de-filtro-do-servidor/contracts/casos-de-teste-das-opcoes.md`.
Banco SQLite em memoria com os repositorios reais do vinculo e da transferencia; Estrutura
Organizacional (estrutura ativa, arvore de cargos e nomes) e a Auth API sao dubles. A
resposta e conferida contra os esquemas do contrato oficial de Usuarios.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_active_structure,
    get_job_title_hierarchy,
    get_official_link_repository,
    get_permission_resolver,
    get_structure_directory,
)
from users_api.api.transfer import get_transfer_repository
from users_api.application.ports.invitation import StructureUnavailableError
from users_api.domain.invitation import LinkNames
from users_api.domain.permissions import (
    INVITATIONS_CREATE,
    USERS_READ,
    USERS_TRANSFER,
    GrantedPermission,
    Principal,
)
from users_api.domain.structure_options import (
    ActiveJobTitle,
    ActiveProperty,
    ActiveSector,
    ActiveStructure,
)
from users_api.infrastructure.database import (
    Base,
    RoleModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_transfer_repository import (
    PostgresTransferRepository,
)
from users_api.main import app

CONTRACT = (
    Path(__file__).resolve().parents[4] / "docs/04-contratos/openapi/usuarios.openapi.yaml"
)

# Estrutura ativa: `p-velha`, `s-antigo` e `c-extinto` estao inativos e ficam de fora.
TREE = ActiveStructure(
    properties=(
        ActiveProperty("p-batel", "Hotel Batel", "hotel"),
        ActiveProperty("p-centro", "Hotel Centro", "hotel"),
        ActiveProperty("p-sede", "Sede", "headquarters"),
    ),
    property_type_sectors={
        "hotel": ("s-governanca", "s-recepcao"),
        "headquarters": ("s-financeiro",),
    },
    sectors=(
        ActiveSector("s-financeiro", "Financeiro", ("c-analista", "c-diretor")),
        ActiveSector("s-governanca", "Governança", ("c-camareira",)),
        ActiveSector("s-recepcao", "Recepção", ("c-gerente-recepcao", "c-recepcionista")),
    ),
    job_titles=(
        ActiveJobTitle("c-analista", "Analista", "c-diretor"),
        ActiveJobTitle("c-camareira", "Camareira", "c-gerente-hotel"),
        ActiveJobTitle("c-diretor", "Diretor", None),
        ActiveJobTitle("c-gerente-hotel", "Gerente de hotel", None),
        ActiveJobTitle("c-gerente-recepcao", "Gerente de recepção", "c-gerente-hotel"),
        ActiveJobTitle("c-recepcionista", "Recepcionista", "c-gerente-recepcao"),
    ),
)
# Nomes em qualquer situacao, como a consulta de `getUser`.
ALL_NAMES = {
    "p-velha": "Hotel Velho",
    "s-antigo": "Setor antigo",
    "c-extinto": "Cargo extinto",
    **{item.id: item.name for item in TREE.properties},
    **{item.id: item.name for item in TREE.sectors},
    **{item.id: item.name for item in TREE.job_titles},
}
PARENTS = {item.id: item.parent_job_title_id for item in TREE.job_titles}

# (id, situacao, perfis, vinculo)
USERS: list[tuple[str, str, tuple[str, ...], tuple[str, str, str] | None]] = [
    ("ana", "active", ("gerencia",), ("p-sede", "s-financeiro", "c-diretor")),
    ("bruno", "active", ("gerencia",), ("p-batel", "s-recepcao", "c-gerente-hotel")),
    ("carla", "active", ("gerencia",), ("p-batel", "s-recepcao", "c-gerente-recepcao")),
    ("davi", "active", ("gerencia",), None),
    ("admin", "active", ("admin",), None),
    ("carla-recep", "active", ("gerencia",), ("p-batel", "s-recepcao", "c-recepcionista")),
    ("recep-batel", "active", ("recepcao",), ("p-batel", "s-recepcao", "c-recepcionista")),
    ("recep-centro", "active", ("recepcao",), ("p-centro", "s-recepcao", "c-recepcionista")),
    ("camareira-centro", "active", ("recepcao",), ("p-centro", "s-governanca", "c-camareira")),
    ("gerente-hotel-2", "active", ("gerencia",), ("p-batel", "s-recepcao", "c-gerente-hotel")),
    ("admin-colab", "active", ("admin",), ("p-sede", "s-financeiro", "c-analista")),
    ("analista-extinto", "active", ("recepcao",), ("p-sede", "s-financeiro", "c-extinto")),
    ("admin-inicial", "active", ("admin",), None),
    ("inativo", "inactive", ("recepcao",), None),
    ("convidado", "invited", ("recepcao",), ("p-batel", "s-recepcao", "c-recepcionista")),
]

# Escopo das tres permissoes por pessoa (`None` = sem escopo).
SCOPES: dict[str, str | None] = {
    "ana": None,
    "bruno": "property",
    "carla": "sector",
    "carla-recep": "sector",
    "davi": "property",
    "admin": None,
}
PERMISSIONS = (USERS_READ, INVITATIONS_CREATE, USERS_TRANSFER)


class FakeResolver:
    """O token e o id da pessoa; `sem-permissao` e a `ana` sem nenhuma permissao."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        if access_token == "sem-permissao":
            return Principal((), user_id="ana")
        scope = SCOPES[access_token]
        return Principal(
            tuple(GrantedPermission(code, scope) for code in PERMISSIONS),
            user_id=access_token,
        )


@dataclass
class FakeActiveStructure:
    unavailable: bool = False
    calls: list[str | None] = field(default_factory=list)

    def active_structure(self, correlation_id: str | None) -> ActiveStructure:
        self.calls.append(correlation_id)
        if self.unavailable:
            raise StructureUnavailableError
        return TREE


class FakeHierarchy:
    def ancestors(self, job_title_id, access_token, correlation_id):
        chain = []
        current = PARENTS.get(job_title_id)
        while current is not None:
            chain.append(current)
            current = PARENTS.get(current)
        return tuple(chain)


@dataclass
class FakeNames:
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        props, secs, jobs = list(property_ids), list(sector_ids), list(job_title_ids)
        self.calls.append((*props, *secs, *jobs))
        return LinkNames(
            properties={p: ALL_NAMES[p] for p in props},
            sectors={s: ALL_NAMES[s] for s in secs},
            job_titles={j: ALL_NAMES[j] for j in jobs},
        )


@dataclass
class OptionsApi:
    client: TestClient
    structure: FakeActiveStructure
    names: FakeNames

    def get(self, path: str, token: str = "ana"):
        return self.client.get(
            f"/api/v1/users{path}",
            headers={"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"},
        )


def options_api() -> Iterator[OptionsApi]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        for code in ("admin", "gerencia", "recepcao"):
            session.add(RoleModel(code=code, name=code.title(), protected=code == "admin"))
        for user_id, status, _, _ in USERS:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name="Nome",
                    last_name=user_id,
                )
            )
        session.flush()
        for user_id, _, roles, link in USERS:
            session.add_all(UserRoleModel(user_id=user_id, role_code=role) for role in roles)
            if link is not None:
                session.add(
                    UserOfficialLinkModel(
                        user_id=user_id,
                        property_id=link[0],
                        sector_id=link[1],
                        job_title_id=link[2],
                    )
                )

    structure, names = FakeActiveStructure(), FakeNames()
    app.dependency_overrides[get_permission_resolver] = FakeResolver
    app.dependency_overrides[get_active_structure] = lambda: structure
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )
    app.dependency_overrides[get_transfer_repository] = lambda: PostgresTransferRepository(factory)
    app.dependency_overrides[get_job_title_hierarchy] = FakeHierarchy
    app.dependency_overrides[get_structure_directory] = lambda: names
    try:
        yield OptionsApi(TestClient(app), structure, names)
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


# --- Conferencia contra o contrato oficial ------------------------------------------------

_SCHEMAS: dict[str, Any] | None = None


def _schemas() -> dict[str, Any]:
    global _SCHEMAS
    if _SCHEMAS is None:
        _SCHEMAS = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))["components"]["schemas"]
    return _SCHEMAS


def _resolve(schema: dict[str, Any]) -> dict[str, Any]:
    while "$ref" in schema:
        schema = _schemas()[schema["$ref"].rsplit("/", 1)[-1]]
    return schema


def assert_matches(value: Any, schema_name: str) -> None:
    """Confere tipos, `required`, `additionalProperties: false`, `nullable` e `enum`."""

    _check(value, {"$ref": f"#/components/schemas/{schema_name}"}, schema_name)


def _check(value: Any, schema: dict[str, Any], where: str) -> None:
    nullable = schema.get("nullable", False)
    schema = _resolve(schema)
    nullable = nullable or schema.get("nullable", False)
    if value is None:
        assert nullable, f"{where}: nulo fora do contrato"
        return
    for part in schema.get("allOf", []):
        _check(value, part, where)
    if "enum" in schema:
        assert value in schema["enum"], f"{where}: {value!r} fora do enum"
    kind = schema.get("type")
    if kind == "object" or "properties" in schema:
        assert isinstance(value, dict), f"{where}: objeto esperado"
        assert set(schema.get("required", [])) <= set(value), f"{where}: faltam campos"
        if schema.get("additionalProperties") is False:
            assert set(value) <= set(schema.get("properties", {})), f"{where}: campo extra"
        for name, item in value.items():
            if name in schema.get("properties", {}):
                _check(item, schema["properties"][name], f"{where}.{name}")
    elif kind == "array":
        assert isinstance(value, list), f"{where}: lista esperada"
        for index, item in enumerate(value):
            _check(item, schema["items"], f"{where}[{index}]")
    elif kind == "string":
        assert isinstance(value, str), f"{where}: texto esperado"
    elif kind == "boolean":
        assert isinstance(value, bool), f"{where}: booleano esperado"


def shape(data: dict[str, Any]) -> dict[str, dict[str, list[str]]]:
    """Propriedade -> setor -> ids dos cargos, para comparar a arvore cortada."""

    return {
        prop["id"]: {
            sector["id"]: [job_title["id"] for job_title in sector["jobTitles"]]
            for sector in prop["sectors"]
        }
        for prop in data["properties"]
    }
