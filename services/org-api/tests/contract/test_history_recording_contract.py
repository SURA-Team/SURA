"""Historico da estrutura nas respostas HTTP (SPEC-012, T014 e T015).

Cenario 1.5 (SC-001): a operacao recusada com 400, 403, 409, 412 ou 428 nao deixa item.
FR-014: com o Servico de Usuarios fora, a edicao do cargo e a do setor concluem, e o item
fica com `actor.name` nulo.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Any

import pytest
from history_support import history_summary
from property_contract_support import ContractContext, contract_context, property_body
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from org_api.api.dependencies import (
    get_job_title_code_sequence,
    get_org_settings,
    get_permission_resolver,
    get_property_manager_change_repository,
    get_structure_link_counter,
)
from org_api.api.internal_auth import SERVICE_IDENTIFIER, get_service_token_verifier
from org_api.application.ports.sector_link_counter import SectorLinkCount
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.ports.structure_link_counter import StructureLinkCount
from org_api.domain import permissions
from org_api.domain.permissions import GrantedPermission, Principal
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryPropertyManagerChangeRepository,
)
from org_api.main import app
from org_api.settings import load_org_settings

ALL = "token-completo"
READ_ONLY = "token-so-leitura"
READ = (permissions.PROPERTIES_READ, permissions.SECTORS_READ, permissions.JOB_TITLES_READ)
WRITE = (
    permissions.PROPERTIES_CREATE,
    permissions.PROPERTIES_UPDATE,
    permissions.PROPERTY_SECTOR_MANAGERS_UPDATE,
    permissions.PROPERTY_TYPES_SECTORS_UPDATE,
    permissions.SECTORS_CREATE,
    permissions.SECTORS_UPDATE,
    permissions.SECTOR_JOB_TITLES_UPDATE,
    permissions.JOB_TITLES_CREATE,
    permissions.JOB_TITLES_UPDATE,
    permissions.JOB_TITLES_DELETE,
)
OTHER_DOCUMENT = "11222333000181"
ISSUER = ServiceTokenIssuer()
# Operacoes com controle otimista: exigem `If-Match` (428) e conferem a versao (412).
VERSIONED = (
    "updateProperty",
    "inactivateProperty",
    "activateProperty",
    "replacePropertySectorManagers",
    "replacePropertyTypeSectors",
    "updateSector",
    "inactivateSector",
    "activateSector",
    "replaceSectorJobTitles",
)
UNVERSIONED = (
    "createProperty",
    "createSector",
    "createJobTitle",
    "updateJobTitle",
    "updateJobTitleParent",
    "activateJobTitle",
    "inactivateJobTitle",
    "deleteJobTitle",
)


class _CargoComUsuarios:
    """Contagens do Servico de Usuarios: o cargo indicado tem dois usuarios vinculados."""

    def __init__(self, job_title_id: str) -> None:
        self._job_title_id = job_title_id

    def count_sector(self, sector_id: str) -> StructureLinkCount:
        del sector_id
        return StructureLinkCount(0, 0)

    def count_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> dict[str, StructureLinkCount]:
        del sector_id
        return {
            job_title_id: StructureLinkCount(2 if job_title_id == self._job_title_id else 0, 0)
            for job_title_id in job_title_ids
        }


class _Resolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        codes = READ + WRITE if access_token == ALL else READ

        return Principal("admin-1", tuple(GrantedPermission(code) for code in codes))


@dataclass
class Structure:
    """Hotel com dois setores, cargos em arvore e uma copia inativa de cada registro."""

    api: ContractContext
    property_id: str = ""
    closed_property_id: str = ""
    sector_id: str = ""
    free_sector_id: str = ""
    closed_sector_id: str = ""
    job_title_id: str = ""
    child_job_title_id: str = ""
    closed_job_title_id: str = ""

    def send(
        self,
        method: str,
        path: str,
        body: Any = None,
        etag: str | None = None,
        token: str = ALL,
    ):  # type: ignore[no-untyped-def]
        headers = self.api.headers(token)
        if etag is not None:
            headers["If-Match"] = etag

        return self.api.raw_client.request(method, f"/api/v1{path}", json=body, headers=headers)

    def ok(self, method: str, path: str, body: Any = None, etag: str | None = None) -> str:
        response = self.send(method, path, body, etag)
        assert response.is_success, response.text

        return response.json()["data"].get("id", "")

    def request(self, operation: str) -> tuple[str, str, Any, str | None]:
        """Metodo, caminho, corpo valido e `ETag` atual de cada operacao."""

        property_path = f"/properties/{self.property_id}"
        sector_path = f"/sectors/{self.sector_id}"
        managers_path = f"{property_path}/sectors/{self.sector_id}/managers"
        types_path = "/property-types/hotel/sectors"
        cargo_path = f"/job-titles/{self.child_job_title_id}"
        update = property_body(city="Londrina")
        update.pop("type")
        manager = [{"id": "user-20", "primary": True}]
        sector_manager = [{"userId": "user-20", "primary": True}]
        requests: dict[str, tuple[str, str, Any]] = {
            "createProperty": ("POST", "/properties", property_body(document="11444777000161")),
            "updateProperty": ("PUT", property_path, update),
            "inactivateProperty": ("POST", f"{property_path}/inactivate", None),
            "activateProperty": (
                "POST",
                f"/properties/{self.closed_property_id}/activate",
                {"managers": manager},
            ),
            "replacePropertySectorManagers": ("PUT", managers_path, {"managers": sector_manager}),
            "replacePropertyTypeSectors": ("PUT", types_path, {"sectorIds": []}),
            "createSector": ("POST", "/sectors", {"name": "Lazer", "type": "operational"}),
            "updateSector": ("PUT", sector_path, {"name": "Portaria", "type": "operational"}),
            "inactivateSector": ("POST", f"/sectors/{self.free_sector_id}/inactivate", None),
            "activateSector": ("POST", f"/sectors/{self.closed_sector_id}/activate", None),
            "replaceSectorJobTitles": (
                "PUT",
                f"{sector_path}/job-titles",
                {"jobTitleIds": [self.child_job_title_id]},
            ),
            "createJobTitle": ("POST", "/job-titles", {"name": "Mensageiro"}),
            "updateJobTitle": ("PUT", cargo_path, {"name": "Capitão porteiro"}),
            "updateJobTitleParent": ("PUT", f"{cargo_path}/parent", {"parentJobTitleId": None}),
            "activateJobTitle": ("POST", f"/job-titles/{self.closed_job_title_id}/activate", None),
            "inactivateJobTitle": ("POST", f"{cargo_path}/inactivate", None),
            "deleteJobTitle": ("DELETE", cargo_path, None),
        }
        method, path, body = requests[operation]

        return method, path, body, self.etag(operation, path) if operation in VERSIONED else None

    def etag(self, operation: str, path: str) -> str:
        read = path.removesuffix("/inactivate").removesuffix("/activate")
        if operation == "replacePropertySectorManagers":
            read = read.removesuffix("/managers")
        response = self.send("GET", read)
        assert response.status_code == 200, response.text

        return response.headers["ETag"]


@pytest.fixture
def structure() -> Iterator[Structure]:
    context = contract_context()
    api = next(context)
    codes = InMemoryCodeSequence()
    app.dependency_overrides[get_permission_resolver] = _Resolver
    app.dependency_overrides[get_job_title_code_sequence] = lambda: codes
    try:
        yield _build(Structure(api))
    finally:
        context.close()


def _build(st: Structure) -> Structure:
    def sector(name: str) -> str:
        return st.ok("POST", "/sectors", {"name": name, "type": "operational"})

    st.sector_id, st.free_sector_id, st.closed_sector_id = map(
        sector, ("Recepção", "Cozinha", "Eventos")
    )
    st.ok("POST", f"/sectors/{st.closed_sector_id}/inactivate", etag='"v1"')
    st.job_title_id = st.ok("POST", "/job-titles", {"name": "Gerente"})
    st.child_job_title_id = st.ok("POST", "/job-titles", {"name": "Recepcionista"})
    st.closed_job_title_id = st.ok("POST", "/job-titles", {"name": "Telefonista"})
    st.ok("POST", f"/job-titles/{st.closed_job_title_id}/inactivate")
    parent = {"parentJobTitleId": st.job_title_id}
    st.ok("PUT", f"/job-titles/{st.child_job_title_id}/parent", parent)
    cargos = {"jobTitleIds": [st.job_title_id]}
    st.ok("PUT", f"/sectors/{st.sector_id}/job-titles", cargos, '"v1"')
    st.ok("PUT", "/property-types/hotel/sectors", {"sectorIds": [st.sector_id]}, '"v1"')
    st.property_id = st.ok("POST", "/properties", property_body())
    closed = property_body(name="Rede Andrade Litoral", document=OTHER_DOCUMENT)
    st.closed_property_id = st.ok("POST", "/properties", closed)
    st.ok("POST", f"/properties/{st.closed_property_id}/inactivate", etag='"v1"')
    pair = (st.property_id, st.sector_id)
    st.api.managers.sector_collaborators.setdefault(pair, set()).update({"user-20"})

    return st


def _refused(st: Structure, status: int, *request: Any, token: str = ALL) -> None:
    before = st.api.history.entries

    response = st.send(*request, token=token)

    assert response.status_code == status, response.text
    assert st.api.history.entries == before


@pytest.mark.parametrize("operation", [*VERSIONED, *UNVERSIONED])
def test_OperacaoConcluidaGravaItem(structure: Structure, operation: str) -> None:
    # Prova que os pedidos das recusas abaixo valem: sem a recusa, cada um grava.
    request = structure.request(operation)
    before = len(structure.api.history.entries)

    response = structure.send(*request)

    assert response.is_success, response.text
    recorded = len(structure.api.history.entries) - before
    # A exclusao do cargo nao tem item proprio (research D5).
    assert (recorded == 0) if operation == "deleteJobTitle" else (recorded > 0)


@pytest.mark.parametrize("operation", [*VERSIONED, *UNVERSIONED])
def test_Cenario1_5_SemPermissaoNaoDeixaItem(structure: Structure, operation: str) -> None:
    _refused(structure, 403, *structure.request(operation), token=READ_ONLY)


@pytest.mark.parametrize("operation", VERSIONED)
def test_Cenario1_5_VersaoVencidaOuAusenteNaoDeixaItem(
    structure: Structure, operation: str
) -> None:
    method, path, body, _ = structure.request(operation)

    _refused(structure, 412, method, path, body, '"v99"')
    _refused(structure, 428, method, path, body, None)


INVALID_BODIES = {
    "createProperty": {},
    "updateProperty": {},
    "activateProperty": {"managers": []},
    "replacePropertySectorManagers": {"managers": [{"userId": "user-404", "primary": True}]},
    "replacePropertyTypeSectors": {"sectorIds": ["inexistente"]},
    "createSector": {"name": ""},
    "updateSector": {"name": ""},
    "replaceSectorJobTitles": {"jobTitleIds": ["inexistente"]},
    "createJobTitle": {"name": ""},
    "updateJobTitle": {"name": ""},
    "updateJobTitleParent": {"parentJobTitleId": "inexistente"},
}


@pytest.mark.parametrize("operation", INVALID_BODIES)
def test_Cenario1_5_DadosInvalidosNaoDeixamItem(structure: Structure, operation: str) -> None:
    method, path, _, etag = structure.request(operation)

    _refused(structure, 400, method, path, INVALID_BODIES[operation], etag)


def test_Cenario1_5_ConflitoNaPropriedadeNaoDeixaItem(structure: Structure) -> None:
    api = structure.api
    _refused(structure, 409, "POST", "/properties", property_body())
    method, path, body, etag = structure.request("updateProperty")
    _refused(structure, 409, method, path, {**body, "document": OTHER_DOCUMENT}, etag)
    api.counter.counts[structure.property_id] = 3
    _refused(structure, 409, *structure.request("inactivateProperty"))


def test_Cenario1_5_ConflitoNoSetorNaoDeixaItem(structure: Structure) -> None:
    body = {"name": "Cozinha", "type": "operational"}
    _refused(structure, 409, "POST", "/sectors", body)
    method, path, _, etag = structure.request("updateSector")
    _refused(structure, 409, method, path, body, etag)
    # So o vinculo com um tipo de propriedade impede a inativacao do setor (SPEC-010, D6).
    structure.api.sector_links.links[structure.free_sector_id] = SectorBlockingLinks(
        property_types=("hotel",)
    )
    _refused(structure, 409, *structure.request("inactivateSector"))


def test_Cenario1_5_ConflitoNoCargoNaoDeixaItem(structure: Structure) -> None:
    parent_path = f"/job-titles/{structure.job_title_id}"
    _refused(structure, 409, "POST", "/job-titles", {"name": "Gerente"})
    method, path, _, _ = structure.request("updateJobTitle")
    _refused(structure, 409, method, path, {"name": "Gerente"})
    cycle = {"parentJobTitleId": structure.child_job_title_id}
    _refused(structure, 409, "PUT", f"{parent_path}/parent", cycle)
    # So usuario com vinculo oficial impede a inativacao do cargo; cargos abaixo nao (SPEC-010, D7).
    app.dependency_overrides[get_structure_link_counter] = lambda: _CargoComUsuarios(
        structure.job_title_id
    )
    _refused(structure, 409, "POST", f"{parent_path}/inactivate")
    _refused(structure, 409, "DELETE", parent_path)


def test_Cenario1_5_RetiradaDeSetorDoTipoBloqueadaNaoDeixaItem(structure: Structure) -> None:
    pair = (structure.sector_id, structure.property_id)
    structure.api.sector_link_counts.counts[pair] = SectorLinkCount(2, 0)

    _refused(structure, 409, *structure.request("replacePropertyTypeSectors"))


def test_Cenario1_5_MudancaDeUsuarioRecusadaNaoDeixaItem(structure: Structure) -> None:
    changes = InMemoryPropertyManagerChangeRepository(structure.api.repository)
    app.dependency_overrides[get_property_manager_change_repository] = lambda: changes
    path = "/property-managers/user-changes/i-1"
    # O `user-10` e o unico responsavel da propriedade ativa.
    body = {"userId": "user-10", "kind": "inactivation", "requestedBy": "admin-1"}

    _refused(structure, 409, "PUT", path, body)
    _refused(structure, 400, "PUT", path, {**body, "kind": "outro"})

    # O token de servico (ADR-031) so e exigido fora de `local` e `test`.
    settings = load_org_settings(
        {"SURA_ENV": "production", "SERVICE_CLIENT_SECRET": "segredo-de-teste"}
    )
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_org_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier
    before = structure.api.history.entries
    other_service = ISSUER.issue(caller="arquivos", audience=SERVICE_IDENTIFIER)
    for token, status in ((None, 401), (other_service, 403)):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        response = structure.api.raw_client.put(f"/api/v1{path}", json=body, headers=headers)
        assert response.status_code == status, response.text
    assert structure.api.history.entries == before


@pytest.mark.parametrize(
    ("operation", "expected"),
    [("updateJobTitle", "Capitão porteiro"), ("updateSector", "Portaria")],
)
def test_ServicoDeUsuariosForaNaoImpedeAEdicao(
    structure: Structure, operation: str, expected: str
) -> None:
    # Caso de borda e FR-014: o item guarda o identificador do autor, sem o nome.
    before = len(structure.api.history.entries)
    structure.api.history_names.available = False

    response = structure.send(*structure.request(operation))

    assert response.status_code == 200, response.text
    assert response.json()["data"]["name"] == expected
    (entry,) = structure.api.history.entries[before:]
    assert (entry.actor.id, entry.actor.name) == ("admin-1", None)
    ((_, action, origin, changes),) = history_summary([entry])
    assert (action, origin, changes["name"][1]) == ("updated", None, expected)
