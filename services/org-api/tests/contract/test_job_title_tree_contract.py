"""Arvore de cargos do contrato de Estrutura Organizacional (TASK-ORG-057, ADR-030).

`updateJobTitleParent`, o filtro `descendantOf` de `listJobTitles`, `parentJobTitleId`
no `JobTitle` e a inativacao com cargos inferiores, que nao bloqueiam (ADR-052, SPEC-010).
"""

from __future__ import annotations

from typing import Any

import pytest
from job_title_contract_support import (
    EDITOR_TOKEN,
    READER_TOKEN,
    UNAVAILABLE_TOKEN,
    JobTitleContractContext,
)

from org_api.application.ports.job_title_usage_inspector import JobTitleUsage
from org_api.domain.audit import AuditAction


def _set_parent(
    jt: JobTitleContractContext,
    job_title_id: str,
    body: dict[str, Any],
    token: str | None = None,
):
    headers = jt.headers(token) if token else jt.headers()
    return jt.client.put(f"/api/v1/job-titles/{job_title_id}/parent", json=body, headers=headers)


def _place_under(jt: JobTitleContractContext, job_title_id: str, parent_id: str | None) -> None:
    response = _set_parent(jt, job_title_id, {"parentJobTitleId": parent_id})
    assert response.status_code == 200, response.text


def _list_ids(jt: JobTitleContractContext, **params: str) -> list[str]:
    response = jt.client.get("/api/v1/job-titles", params=params, headers=jt.headers())
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["data"]["items"]]


# Criterio 1


def test_DefineOSuperiorEDevolveOCargoComParentJobTitleId(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção", description="Coordena a recepção.")

    response = _set_parent(jt, manager["id"], {"parentJobTitleId": hotel["id"]})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["data"].pop("updatedAt").endswith("Z")
    assert body == {
        "success": True,
        "data": {
            "id": manager["id"],
            "code": manager["code"],
            "name": "Gerente de recepção",
            "description": "Coordena a recepção.",
            "status": "active",
            "parentJobTitleId": hotel["id"],
        },
    }


def test_AncestorsPassaARefletirANovaCadeia(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    receptionist = jt.create("Recepcionista")
    _place_under(jt, manager["id"], hotel["id"])
    _place_under(jt, receptionist["id"], manager["id"])

    response = jt.client.get(
        f"/api/v1/job-titles/{receptionist['id']}/ancestors", headers=jt.headers()
    )

    assert [item["id"] for item in response.json()["data"]["ancestors"]] == [
        manager["id"],
        hotel["id"],
    ]


def test_TrocarDeSuperiorMoveOsInferioresJunto(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    resort = jt.create("Gerente de resort")
    manager = jt.create("Gerente de recepção")
    receptionist = jt.create("Recepcionista")
    _place_under(jt, manager["id"], hotel["id"])
    _place_under(jt, receptionist["id"], manager["id"])

    _place_under(jt, manager["id"], resort["id"])

    assert set(_list_ids(jt, descendantOf=resort["id"])) == {manager["id"], receptionist["id"]}
    assert _list_ids(jt, descendantOf=hotel["id"]) == []


def test_SoOSuperiorMudaNomeDescricaoESituacaoFicam(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    receptionist = jt.create("Recepcionista", description="Atende hóspedes.")

    _place_under(jt, receptionist["id"], hotel["id"])

    stored = jt.repository.get_by_id(receptionist["id"])
    assert stored.name == "Recepcionista"
    assert stored.data.description == "Atende hóspedes."
    assert stored.is_active
    assert stored.code == receptionist["code"]


# Criterio 2


def test_NullColocaOCargoNoTopo(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    _place_under(jt, manager["id"], hotel["id"])

    response = _set_parent(jt, manager["id"], {"parentJobTitleId": None})

    assert response.status_code == 200, response.text
    assert response.json()["data"]["parentJobTitleId"] is None
    got = jt.client.get(f"/api/v1/job-titles/{manager['id']}", headers=jt.headers())
    assert got.json()["data"]["parentJobTitleId"] is None


def test_CargoNovoNoGetEnaListagemVemComParentJobTitleIdNulo(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    got = jt.client.get(f"/api/v1/job-titles/{created['id']}", headers=jt.headers())
    listed = jt.client.get("/api/v1/job-titles", headers=jt.headers())

    assert created["parentJobTitleId"] is None
    assert got.json()["data"]["parentJobTitleId"] is None
    assert listed.json()["data"]["items"][0]["parentJobTitleId"] is None


def test_ListagemDevolveOSuperiorDeCadaCargo(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    _place_under(jt, manager["id"], hotel["id"])

    items = jt.client.get("/api/v1/job-titles", headers=jt.headers()).json()["data"]["items"]

    assert {item["id"]: item["parentJobTitleId"] for item in items} == {
        hotel["id"]: None,
        manager["id"]: hotel["id"],
    }


# Criterio 3


def _assert_parent_validation_error(response) -> None:  # type: ignore[no-untyped-def]
    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "parentJobTitleId"}


def test_UpdatedAtMudaNaTrocaDoCargoSuperior(jt: JobTitleContractContext) -> None:
    """SPEC-007, D2."""

    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    before = jt.backdate(manager["id"])

    response = _set_parent(jt, manager["id"], {"parentJobTitleId": hotel["id"]})

    assert response.status_code == 200, response.text
    assert response.json()["data"]["updatedAt"] > before


def test_SuperiorInexistenteRetorna400(jt: JobTitleContractContext) -> None:
    manager = jt.create("Gerente de recepção")

    _assert_parent_validation_error(
        _set_parent(jt, manager["id"], {"parentJobTitleId": "job-title-inexistente"})
    )


def test_SuperiorInativoRetorna400(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    jt.client.post(f"/api/v1/job-titles/{hotel['id']}/inactivate", headers=jt.headers())

    _assert_parent_validation_error(
        _set_parent(jt, manager["id"], {"parentJobTitleId": hotel["id"]})
    )
    assert jt.repository.get_by_id(manager["id"]).parent_job_title_id is None


def test_OProprioCargoComoSuperiorRetorna400(jt: JobTitleContractContext) -> None:
    manager = jt.create("Gerente de recepção")

    _assert_parent_validation_error(
        _set_parent(jt, manager["id"], {"parentJobTitleId": manager["id"]})
    )


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"parentJobTitleId": ""},
        {"parentJobTitleId": 10},
    ],
    ids=["sem-o-campo", "vazio", "numero"],
)
def test_CorpoSemSuperiorValidoRetorna400(jt: JobTitleContractContext, body: dict) -> None:
    manager = jt.create("Gerente de recepção")

    _assert_parent_validation_error(_set_parent(jt, manager["id"], body))


def test_CampoDesconhecidoNoCorpoRetorna400(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")

    response = _set_parent(
        jt, manager["id"], {"parentJobTitleId": hotel["id"], "name": "Outro nome"}
    )

    assert response.status_code == 400
    assert response.json()["error"] == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "name"},
    }


# Criterio 4


def test_SuperiorQueEstaAbaixoDoCargoRetorna409SemAlterarAArvore(
    jt: JobTitleContractContext,
) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    receptionist = jt.create("Recepcionista")
    _place_under(jt, manager["id"], hotel["id"])
    _place_under(jt, receptionist["id"], manager["id"])

    response = _set_parent(jt, hotel["id"], {"parentJobTitleId": receptionist["id"]})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "JOB_TITLE_HIERARCHY_CYCLE"
    assert jt.repository.get_by_id(hotel["id"]).parent_job_title_id is None
    assert jt.repository.get_by_id(manager["id"]).parent_job_title_id == hotel["id"]
    assert jt.repository.get_by_id(receptionist["id"]).parent_job_title_id == manager["id"]


def test_SuperiorImediatamenteAbaixoTambemFormaCiclo(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    _place_under(jt, manager["id"], hotel["id"])

    response = _set_parent(jt, hotel["id"], {"parentJobTitleId": manager["id"]})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "JOB_TITLE_HIERARCHY_CYCLE"


def test_MoverParaUmCargoDeOutroRamoNaoEhCiclo(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    housekeeping = jt.create("Governanta")
    _place_under(jt, manager["id"], hotel["id"])
    _place_under(jt, housekeeping["id"], hotel["id"])

    assert _set_parent(jt, manager["id"], {"parentJobTitleId": housekeeping["id"]}).status_code == 200


# Criterio 5


def test_SemPermissaoDeEdicaoRetorna403(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")

    response = _set_parent(jt, manager["id"], {"parentJobTitleId": hotel["id"]}, READER_TOKEN)

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {
        "requiredPermission": "structures.jobTitles.update"
    }
    assert jt.repository.get_by_id(manager["id"]).parent_job_title_id is None


def test_ComPermissaoDeEdicaoBasta(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")

    response = _set_parent(jt, manager["id"], {"parentJobTitleId": hotel["id"]}, EDITOR_TOKEN)

    assert response.status_code == 200


def test_CargoInexistenteNoCaminhoRetorna404(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")

    response = _set_parent(jt, "job-title-inexistente", {"parentJobTitleId": hotel["id"]})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "JOB_TITLE_NOT_FOUND"


def test_AuthApiIndisponivelRetorna503(jt: JobTitleContractContext) -> None:
    response = _set_parent(jt, "job-title-x", {"parentJobTitleId": None}, UNAVAILABLE_TOKEN)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


# Criterio 6


def test_CadaDefinicaoDoSuperiorGeraAuditoriaERecusaNao(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    before = len(jt.audit.list_events())

    _place_under(jt, manager["id"], hotel["id"])
    _place_under(jt, manager["id"], None)
    _set_parent(jt, manager["id"], {"parentJobTitleId": manager["id"]})

    events = jt.audit.list_events()[before:]
    assert [event.action for event in events] == [
        AuditAction.JOB_TITLE_PARENT_UPDATED,
        AuditAction.JOB_TITLE_PARENT_UPDATED,
    ]
    assert [event.resource_id for event in events] == [manager["id"], manager["id"]]
    assert [event.user_id for event in events] == ["admin-1", "admin-1"]
    assert events[0].metadata == {
        "previousParentJobTitleId": None,
        "parentJobTitleId": hotel["id"],
    }
    assert events[1].metadata == {
        "previousParentJobTitleId": hotel["id"],
        "parentJobTitleId": None,
    }


def test_CorrelacaoChegaAAuditoriaDoSuperior(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")

    jt.client.put(
        f"/api/v1/job-titles/{manager['id']}/parent",
        json={"parentJobTitleId": hotel["id"]},
        headers={**jt.headers(), "X-Correlation-ID": "corr-arvore-1"},
    )

    assert jt.audit.list_events()[-1].correlation_id == "corr-arvore-1"


# Criterio 7


def test_DescendantOfDevolveOsInferioresEmQualquerNivelSemOProprio(
    jt: JobTitleContractContext,
) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    receptionist = jt.create("Recepcionista")
    housekeeping = jt.create("Governanta")
    outsider = jt.create("Cozinheiro")
    _place_under(jt, manager["id"], hotel["id"])
    _place_under(jt, receptionist["id"], manager["id"])
    _place_under(jt, housekeeping["id"], hotel["id"])

    assert set(_list_ids(jt, descendantOf=hotel["id"])) == {
        manager["id"],
        receptionist["id"],
        housekeeping["id"],
    }
    assert _list_ids(jt, descendantOf=manager["id"]) == [receptionist["id"]]
    assert outsider["id"] not in _list_ids(jt, descendantOf=hotel["id"])


def test_DescendantOfInexistenteDevolvePaginaVazia(jt: JobTitleContractContext) -> None:
    jt.create("Recepcionista")

    response = jt.client.get(
        "/api/v1/job-titles", params={"descendantOf": "job-title-inexistente"}, headers=jt.headers()
    )

    assert response.status_code == 200
    assert response.json()["data"] == {
        "items": [],
        "indicators": {"activeCount": 0, "inactiveCount": 0, "totalCount": 0},
        "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0},
    }


def test_CargoSemInferioresDevolvePaginaVazia(jt: JobTitleContractContext) -> None:
    receptionist = jt.create("Recepcionista")

    assert _list_ids(jt, descendantOf=receptionist["id"]) == []


def test_DescendantOfCombinaComBuscaSituacaoEPaginacao(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    names = ["Recepcionista A", "Recepcionista B", "Recepcionista C", "Governanta"]
    created = {name: jt.create(name) for name in names}
    for job_title in created.values():
        _place_under(jt, job_title["id"], hotel["id"])
    jt.create("Recepcionista sem superior")
    jt.client.post(
        f"/api/v1/job-titles/{created['Recepcionista C']['id']}/inactivate", headers=jt.headers()
    )

    response = jt.client.get(
        "/api/v1/job-titles",
        params={"descendantOf": hotel["id"], "search": "recep", "pageSize": "1", "page": "2"},
        headers=jt.headers(),
    )
    inactive = _list_ids(jt, descendantOf=hotel["id"], status="inactive")

    body = response.json()["data"]
    assert [item["id"] for item in body["items"]] == [created["Recepcionista B"]["id"]]
    assert body["pagination"] == {"page": 2, "pageSize": 1, "totalItems": 2, "totalPages": 2}
    assert inactive == [created["Recepcionista C"]["id"]]


def test_DescendantOfVazioRetorna400(jt: JobTitleContractContext) -> None:
    response = jt.client.get(
        "/api/v1/job-titles", params={"descendantOf": ""}, headers=jt.headers()
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "descendantOf"}


# Criterio 8


def test_InferiorAtivoNaoImpedeAInativacaoEPassaAoTopo(
    jt: JobTitleContractContext,
) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    receptionist = jt.create("Recepcionista")
    _place_under(jt, manager["id"], hotel["id"])
    _place_under(jt, receptionist["id"], manager["id"])

    response = jt.client.post(f"/api/v1/job-titles/{hotel['id']}/inactivate", headers=jt.headers())

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "inactive"
    for job_title_id, parent_id in ((manager["id"], None), (receptionist["id"], manager["id"])):
        subordinate = jt.repository.get_by_id(job_title_id)
        assert (subordinate.is_active, subordinate.parent_job_title_id) == (True, parent_id)


def test_InferiorInativoNaoImpedeAInativacao(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    _place_under(jt, manager["id"], hotel["id"])
    jt.client.post(f"/api/v1/job-titles/{manager['id']}/inactivate", headers=jt.headers())

    response = jt.client.post(f"/api/v1/job-titles/{hotel['id']}/inactivate", headers=jt.headers())

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "inactive"


def test_ComOcupantesOsInferioresVemSoNosEfeitos(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel")
    manager = jt.create("Gerente de recepção")
    _place_under(jt, manager["id"], hotel["id"])
    jt.usage.usage = JobTitleUsage(linked_users_count=3)

    response = jt.client.post(f"/api/v1/job-titles/{hotel['id']}/inactivate", headers=jt.headers())

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "JOB_TITLE_HAS_LINKED_USERS"
    assert response.json()["error"]["details"] == {
        "linkedUsersCount": 3,
        "effects": {"pendingInvitationsCount": 0, "subordinatesCount": 1},
    }
    assert jt.repository.get_by_id(hotel["id"]).is_active
