"""Contrato HTTP de consulta e cadastro de cargo (TASK-ORG-004, ADR-020).

Os criterios de aceite cobertos aqui sao os da Task: `GET /job-titles` com paginacao,
`GET /roles` com 404, busca por trecho do nome, 403 sem `structures.jobTitles.read` e o
cadastro sob a permissao propria.
"""

from __future__ import annotations

import pytest
from job_title_contract_support import (
    CREATOR_TOKEN,
    INVALID_TOKEN,
    PASSWORD_CHANGE_TOKEN,
    READER_TOKEN,
    SCOPED_TOKEN,
    UNAVAILABLE_TOKEN,
    JobTitleContractContext,
)

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.audit import AuditAction

JOB_TITLE_FIELDS = {"id", "code", "name", "status", "updatedAt"}


def test_ListagemRespondeComPaginacaoEOrdenaPorNome(jt: JobTitleContractContext) -> None:
    for name in ("Recepcionista", "Auxiliar", "Camareira"):
        jt.create(name)

    response = jt.client.get("/api/v1/job-titles", headers=jt.headers())

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert [item["name"] for item in body["data"]["items"]] == [
        "Auxiliar",
        "Camareira",
        "Recepcionista",
    ]
    assert body["data"]["pagination"] == {
        "page": 1,
        "pageSize": 20,
        "totalItems": 3,
        "totalPages": 1,
    }
    assert all(JOB_TITLE_FIELDS <= item.keys() for item in body["data"]["items"])


def test_ListagemRespeitaPaginaETamanho(jt: JobTitleContractContext) -> None:
    for number in range(1, 6):
        jt.create(f"Cargo {number:02d}")

    response = jt.client.get("/api/v1/job-titles?page=2&pageSize=2", headers=jt.headers())

    data = response.json()["data"]
    assert [item["name"] for item in data["items"]] == ["Cargo 03", "Cargo 04"]
    assert data["pagination"] == {"page": 2, "pageSize": 2, "totalItems": 5, "totalPages": 3}


def test_PaginaAlemDaUltimaDevolveAUltimaEOSeuNumero(jt: JobTitleContractContext) -> None:
    for number in range(1, 4):
        jt.create(f"Cargo {number:02d}")

    response = jt.client.get("/api/v1/job-titles?page=9&pageSize=2", headers=jt.headers())

    data = response.json()["data"]
    assert data["pagination"]["page"] == 2
    assert [item["name"] for item in data["items"]] == ["Cargo 03"]


def test_BuscaPorTrechoDoNomeNaoDiferenciaMaiusculas(jt: JobTitleContractContext) -> None:
    for name in ("Recepcionista", "Gerente de Recepção", "Camareira"):
        jt.create(name)

    response = jt.client.get("/api/v1/job-titles?search=RECEP", headers=jt.headers())

    assert [item["name"] for item in response.json()["data"]["items"]] == [
        "Gerente de Recepção",
        "Recepcionista",
    ]


def test_OrdenacaoPorCriacaoDescendente(jt: JobTitleContractContext) -> None:
    for name in ("Primeiro", "Segundo", "Terceiro"):
        jt.create(name)

    response = jt.client.get(
        "/api/v1/job-titles?sortBy=createdAt&sortOrder=desc", headers=jt.headers()
    )

    assert [item["name"] for item in response.json()["data"]["items"]] == [
        "Terceiro",
        "Segundo",
        "Primeiro",
    ]


def test_ListagemNaoDevolveInativosPorPadraoEFiltraPorSituacao(
    jt: JobTitleContractContext,
) -> None:
    jt.create("Ativo")
    inactive = jt.create("Inativo")
    jt.repository.save(jt.repository.get_by_id(inactive["id"]).inactivate(), NO_HISTORY)

    default = jt.client.get("/api/v1/job-titles", headers=jt.headers())
    only_inactive = jt.client.get("/api/v1/job-titles?status=inactive", headers=jt.headers())

    assert [item["name"] for item in default.json()["data"]["items"]] == ["Ativo"]
    assert [item["name"] for item in only_inactive.json()["data"]["items"]] == ["Inativo"]


def test_StatusAllDevolveAtivosEInativosComOTotalDosDois(jt: JobTitleContractContext) -> None:
    """Opcao "Todas" do filtro de situacao (SPEC-007, D1; DEC-012)."""

    jt.create("Ativo")
    inactive = jt.create("Inativo")
    jt.repository.save(jt.repository.get_by_id(inactive["id"]).inactivate(), NO_HISTORY)

    every = jt.client.get("/api/v1/job-titles?status=all", headers=jt.headers())
    only_active = jt.client.get("/api/v1/job-titles?status=active", headers=jt.headers())

    assert every.status_code == 200
    data = every.json()["data"]
    assert [(item["name"], item["status"]) for item in data["items"]] == [
        ("Ativo", "active"),
        ("Inativo", "inactive"),
    ]
    assert data["pagination"]["totalItems"] == 2
    assert [item["name"] for item in only_active.json()["data"]["items"]] == ["Ativo"]


def test_StatusForaDoContratoRetorna400NoCampoStatus(jt: JobTitleContractContext) -> None:
    response = jt.client.get("/api/v1/job-titles?status=todos", headers=jt.headers())

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]["field"] == "status"


@pytest.mark.parametrize(
    "query",
    [
        "page=0",
        "pageSize=101",
        "pageSize=0",
        "sortBy=code",
        "sortOrder=up",
        "status=todos",
        "sectorType=hotel",
        "desconhecido=1",
    ],
)
def test_ParametroDeConsultaInvalidoOuDesconhecidoRetorna400(
    jt: JobTitleContractContext, query: str
) -> None:
    response = jt.client.get(f"/api/v1/job-titles?{query}", headers=jt.headers())

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_UpdatedAtSaiNaListagemNoCadastroENoDetalheEMudaNaEdicao(
    jt: JobTitleContractContext,
) -> None:
    """`updatedAt` em UTC com `Z` em todas as respostas com `JobTitle` (SPEC-007, D2)."""

    created = jt.create("Recepcionista")
    assert created["updatedAt"].endswith("Z")

    listed = jt.client.get("/api/v1/job-titles", headers=jt.headers()).json()["data"]["items"]
    detail = jt.client.get(f"/api/v1/job-titles/{created['id']}", headers=jt.headers())
    assert listed[0]["updatedAt"] == created["updatedAt"]
    assert detail.json()["data"]["updatedAt"] == created["updatedAt"]

    before = jt.backdate(created["id"])
    assert (
        jt.client.get(f"/api/v1/job-titles/{created['id']}", headers=jt.headers()).json()[
            "data"
        ]["updatedAt"]
        == before
    )
    updated = jt.client.put(
        f"/api/v1/job-titles/{created['id']}",
        json={"name": "Recepcionista Sênior"},
        headers=jt.headers(),
    )

    assert updated.status_code == 200
    assert updated.json()["data"]["updatedAt"] > before


def test_RotaAntigaDeCargosNaoExiste(jt: JobTitleContractContext) -> None:
    response = jt.client.get("/api/v1/roles", headers=jt.headers())

    assert response.status_code == 404


def test_CadastroCriaCargoAtivoComCodigoGeradoEDevolveNoDetalhe(
    jt: JobTitleContractContext,
) -> None:
    response = jt.client.post(
        "/api/v1/job-titles",
        json={"name": "Recepcionista", "description": "Atende hóspedes na recepção."},
        headers=jt.headers(),
    )

    assert response.status_code == 201
    created = response.json()["data"]
    assert created["status"] == "active"
    assert created["code"] == "CAR-0001"
    assert created["description"] == "Atende hóspedes na recepção."

    detail = jt.client.get(f"/api/v1/job-titles/{created['id']}", headers=jt.headers())

    assert detail.status_code == 200
    assert detail.json() == {"success": True, "data": created}


def test_CadastroSemDescricaoOmiteOCampo(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    assert "description" not in created


def test_CodigosSaoSequenciais(jt: JobTitleContractContext) -> None:
    assert [jt.create("A")["code"], jt.create("B")["code"]] == ["CAR-0001", "CAR-0002"]


def test_CadastroComNomeRepetidoRetorna409SemGastarCodigo(jt: JobTitleContractContext) -> None:
    jt.create("Recepcionista")

    response = jt.client.post(
        "/api/v1/job-titles", json={"name": "RECEPCIONÍSTA"}, headers=jt.headers()
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "JOB_TITLE_ALREADY_EXISTS"
    assert jt.create("Camareira")["code"] == "CAR-0002"


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "name"),
        ({"name": ""}, "name"),
        ({"name": "   "}, "name"),
        ({"name": "A", "code": "CAR-0009"}, "code"),
        ({"name": "A", "status": "inactive"}, "status"),
        ({"name": "A", "roleIds": []}, "roleIds"),
    ],
)
def test_CadastroInvalidoRetorna400ComOCampoRecusado(
    jt: JobTitleContractContext, body: dict[str, object], field: str
) -> None:
    response = jt.client.post("/api/v1/job-titles", json=body, headers=jt.headers())

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": field}


def test_CadastroGeraAuditoria(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    [event] = jt.audit.list_events()
    assert event.action is AuditAction.JOB_TITLE_CREATED
    assert event.resource_id == created["id"]
    assert event.user_id == "admin-1"


def test_DetalheDeCargoInexistenteRetorna404(jt: JobTitleContractContext) -> None:
    response = jt.client.get("/api/v1/job-titles/job-title-x", headers=jt.headers())

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "JOB_TITLE_NOT_FOUND"


def test_DetalheDevolveCargoInativo(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")
    jt.repository.save(jt.repository.get_by_id(created["id"]).inactivate(), NO_HISTORY)

    response = jt.client.get(f"/api/v1/job-titles/{created['id']}", headers=jt.headers())

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "inactive"


def test_LeituraSemAPermissaoDeLeituraRetorna403ComAPermissaoExigida(
    jt: JobTitleContractContext,
) -> None:
    response = jt.client.get("/api/v1/job-titles", headers=jt.headers(CREATOR_TOKEN))

    assert response.status_code == 403
    assert response.json() == {
        "success": False,
        "error": {
            "code": "FORBIDDEN",
            "message": "Você não tem permissão para esta ação.",
            "details": {"requiredPermission": "structures.jobTitles.read"},
        },
    }


def test_CadastroSemPermissaoDeCadastroRetorna403(jt: JobTitleContractContext) -> None:
    response = jt.client.post(
        "/api/v1/job-titles", json={"name": "Recepcionista"}, headers=jt.headers(READER_TOKEN)
    )

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {
        "requiredPermission": "structures.jobTitles.create"
    }
    assert jt.repository.get_by_name_key("recepcionista") is None


def test_PermissaoCondicionalAEscopoNaoAutorizaOCadastro(jt: JobTitleContractContext) -> None:
    response = jt.client.post(
        "/api/v1/job-titles", json={"name": "Recepcionista"}, headers=jt.headers(SCOPED_TOKEN)
    )

    assert response.status_code == 403


def test_SemTokenRetorna401SemConsultarAAuthApi(jt: JobTitleContractContext) -> None:
    response = jt.client.get("/api/v1/job-titles")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert jt.resolver.calls == []


def test_TokenRecusadoPelaAuthApiRetorna401(jt: JobTitleContractContext) -> None:
    response = jt.client.get("/api/v1/job-titles", headers=jt.headers(INVALID_TOKEN))

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_SenhaTemporariaRetorna403ComOCodigoDaAuthApi(jt: JobTitleContractContext) -> None:
    response = jt.client.get("/api/v1/job-titles", headers=jt.headers(PASSWORD_CHANGE_TOKEN))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"


def test_AuthApiIndisponivelRetorna503(jt: JobTitleContractContext) -> None:
    response = jt.client.get("/api/v1/job-titles", headers=jt.headers(UNAVAILABLE_TOKEN))

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
