"""`getJobTitleAncestors` do contrato de Estrutura Organizacional (TASK-USER-017, ADR-030).

Consumo interno do Servico de Usuarios nas travas do convite e da transferencia.
"""

from __future__ import annotations

from dataclasses import replace

from job_title_contract_support import (
    CREATOR_TOKEN,
    READER_TOKEN,
    SCOPED_TOKEN,
    UNAVAILABLE_TOKEN,
    JobTitleContractContext,
)

from org_api.application.history_recorder import NO_HISTORY


def _set_parent(jt: JobTitleContractContext, job_title_id: str, parent_id: str | None) -> None:
    # Grava direto no repositorio, sem as recusas de `updateJobTitleParent`: o caso do
    # ciclo precisa de uma arvore que a rota nao deixaria montar.
    jt.repository.save(replace(jt.repository.get_by_id(job_title_id), parent_job_title_id=parent_id), NO_HISTORY)


def _ancestors(jt: JobTitleContractContext, job_title_id: str, token: str = READER_TOKEN):
    return jt.client.get(f"/api/v1/job-titles/{job_title_id}/ancestors", headers=jt.headers(token))


def test_DevolveACadeiaDoSuperiorImediatoAoTopoSemOProprioCargo(jt: JobTitleContractContext) -> None:
    hotel = jt.create("Gerente de hotel", description="Gerencia o hotel.")
    manager = jt.create("Gerente de recepção")
    receptionist = jt.create("Recepcionista")
    _set_parent(jt, manager["id"], hotel["id"])
    _set_parent(jt, receptionist["id"], manager["id"])

    response = _ancestors(jt, receptionist["id"])

    assert response.status_code == 200
    body = response.json()
    # `updatedAt` sai em cada superior (SPEC-007, D2); o valor e conferido em outros testes.
    assert all(item.pop("updatedAt").endswith("Z") for item in body["data"]["ancestors"])
    assert body == {
        "success": True,
        "data": {
            "jobTitleId": receptionist["id"],
            "ancestors": [
                {
                    "id": manager["id"],
                    "code": manager["code"],
                    "name": "Gerente de recepção",
                    "parentJobTitleId": hotel["id"],
                    "status": "active",
                },
                {
                    "id": hotel["id"],
                    "code": hotel["code"],
                    "name": "Gerente de hotel",
                    "description": "Gerencia o hotel.",
                    "parentJobTitleId": None,
                    "status": "active",
                },
            ],
        },
    }


def test_CargoNoTopoDevolveListaVazia(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    response = _ancestors(jt, created["id"])

    assert response.status_code == 200
    assert response.json()["data"] == {"jobTitleId": created["id"], "ancestors": []}


def test_SuperiorInativoEntraComASituacao(jt: JobTitleContractContext) -> None:
    manager = jt.create("Gerente de recepção")
    receptionist = jt.create("Recepcionista")
    _set_parent(jt, receptionist["id"], manager["id"])
    jt.repository.save(jt.repository.get_by_id(manager["id"]).inactivate(), NO_HISTORY)

    [ancestor] = _ancestors(jt, receptionist["id"]).json()["data"]["ancestors"]

    assert ancestor["status"] == "inactive"


def test_CicloNaoRepeteCargos(jt: JobTitleContractContext) -> None:
    a = jt.create("Cargo A")
    b = jt.create("Cargo B")
    _set_parent(jt, a["id"], b["id"])
    _set_parent(jt, b["id"], a["id"])

    ancestors = _ancestors(jt, a["id"]).json()["data"]["ancestors"]

    assert [item["id"] for item in ancestors] == [b["id"]]


def test_CargoInexistenteRetorna404(jt: JobTitleContractContext) -> None:
    response = _ancestors(jt, "job-title-x")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "JOB_TITLE_NOT_FOUND"


def test_SemPermissaoDeLeituraRetorna403(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    response = _ancestors(jt, created["id"], CREATOR_TOKEN)

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": "structures.jobTitles.read"}


def test_LeituraSemEscopoBastaComOutraPermissaoCondicional(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    assert _ancestors(jt, created["id"], SCOPED_TOKEN).status_code == 200


def test_AuthApiIndisponivelRetorna503(jt: JobTitleContractContext) -> None:
    response = _ancestors(jt, "job-title-x", UNAVAILABLE_TOKEN)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_CargoNovoNasceNoTopoEAEdicaoPreservaOSuperior(jt: JobTitleContractContext) -> None:
    manager = jt.create("Gerente de recepção")
    receptionist = jt.create("Recepcionista")
    assert jt.repository.get_by_id(receptionist["id"]).parent_job_title_id is None
    _set_parent(jt, receptionist["id"], manager["id"])

    response = jt.client.put(
        f"/api/v1/job-titles/{receptionist['id']}",
        json={"name": "Recepcionista bilíngue"},
        headers=jt.headers(),
    )

    assert response.status_code == 200
    assert jt.repository.get_by_id(receptionist["id"]).parent_job_title_id == manager["id"]
