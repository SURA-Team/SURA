"""Contrato HTTP de edicao, ativacao, inativacao e exclusao de cargo (TASK-ORG-004, ADR-020)."""

from __future__ import annotations

import pytest
from job_title_contract_support import (
    EDITOR_TOKEN,
    READER_TOKEN,
    SCOPED_TOKEN,
    JobTitleContractContext,
)

from org_api.application.ports.job_title_usage_inspector import JobTitleUsage
from org_api.domain.audit import AuditAction


def test_EdicaoTrocaNomeEDescricaoEPreservaCodigoESituacao(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    response = jt.client.put(
        f"/api/v1/job-titles/{created['id']}",
        json={"name": "Recepcionista Sênior", "description": "Lidera a recepção."},
        headers=jt.headers(),
    )

    assert response.status_code == 200
    updated = response.json()["data"]
    assert updated["name"] == "Recepcionista Sênior"
    assert updated["description"] == "Lidera a recepção."
    assert updated["code"] == created["code"]
    assert updated["status"] == "active"


def test_EdicaoPodeLimparADescricao(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista", description="Atende.")

    response = jt.client.put(
        f"/api/v1/job-titles/{created['id']}",
        json={"name": "Recepcionista"},
        headers=jt.headers(),
    )

    assert "description" not in response.json()["data"]


def test_EdicaoComOcupantesAtivosEPermitida(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")
    jt.usage.usage = JobTitleUsage(sectors_count=3, linked_users_count=15)

    response = jt.client.put(
        f"/api/v1/job-titles/{created['id']}",
        json={"name": "Concierge"},
        headers=jt.headers(),
    )

    assert response.status_code == 200


def test_EdicaoComNomeDeOutroCargoRetorna409(jt: JobTitleContractContext) -> None:
    jt.create("Recepcionista")
    other = jt.create("Camareira")

    response = jt.client.put(
        f"/api/v1/job-titles/{other['id']}",
        json={"name": "recepcionista"},
        headers=jt.headers(),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "JOB_TITLE_ALREADY_EXISTS"


@pytest.mark.parametrize(
    ("body", "field"),
    [({}, "name"), ({"name": ""}, "name"), ({"name": "A", "status": "inactive"}, "status")],
)
def test_EdicaoInvalidaRetorna400(
    jt: JobTitleContractContext, body: dict[str, object], field: str
) -> None:
    created = jt.create("Recepcionista")

    response = jt.client.put(
        f"/api/v1/job-titles/{created['id']}", json=body, headers=jt.headers()
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": field}


def test_OperacoesEmCargoInexistenteRetornam404(jt: JobTitleContractContext) -> None:
    calls = [
        jt.client.put("/api/v1/job-titles/x", json={"name": "A"}, headers=jt.headers()),
        jt.client.delete("/api/v1/job-titles/x", headers=jt.headers()),
        jt.client.post("/api/v1/job-titles/x/activate", headers=jt.headers()),
        jt.client.post("/api/v1/job-titles/x/inactivate", headers=jt.headers()),
    ]

    assert [call.status_code for call in calls] == [404, 404, 404, 404]
    assert {call.json()["error"]["code"] for call in calls if call.content} == {
        "JOB_TITLE_NOT_FOUND"
    }


def test_InativacaoEReativacaoAlternamASituacao(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    inactive = jt.client.post(
        f"/api/v1/job-titles/{created['id']}/inactivate", headers=jt.headers()
    )
    active = jt.client.post(f"/api/v1/job-titles/{created['id']}/activate", headers=jt.headers())

    assert inactive.status_code == 200
    assert inactive.json()["data"]["status"] == "inactive"
    assert active.status_code == 200
    assert active.json()["data"]["status"] == "active"


def test_UpdatedAtMudaNaInativacaoENaReativacao(jt: JobTitleContractContext) -> None:
    """SPEC-007, D2."""

    created = jt.create("Recepcionista")
    before = jt.backdate(created["id"])

    inactive = jt.client.post(
        f"/api/v1/job-titles/{created['id']}/inactivate", headers=jt.headers()
    )
    assert inactive.json()["data"]["updatedAt"] > before

    before = jt.backdate(created["id"])
    active = jt.client.post(f"/api/v1/job-titles/{created['id']}/activate", headers=jt.headers())
    assert active.json()["data"]["updatedAt"] > before


def test_InativarCargoJaInativoRetorna409(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")
    jt.client.post(f"/api/v1/job-titles/{created['id']}/inactivate", headers=jt.headers())

    response = jt.client.post(
        f"/api/v1/job-titles/{created['id']}/inactivate", headers=jt.headers()
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "JOB_TITLE_ALREADY_INACTIVE"


def test_AtivarCargoJaAtivoRetorna409(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    response = jt.client.post(f"/api/v1/job-titles/{created['id']}/activate", headers=jt.headers())

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "JOB_TITLE_ALREADY_ACTIVE"


def test_InativarComOcupantesRetorna409ComAsContagens(
    jt: JobTitleContractContext,
) -> None:
    created = jt.create("Recepcionista")
    jt.usage.usage = JobTitleUsage(linked_users_count=15, pending_invitations_count=1)

    response = jt.client.post(
        f"/api/v1/job-titles/{created['id']}/inactivate", headers=jt.headers()
    )

    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "JOB_TITLE_HAS_LINKED_USERS",
        "message": "O cargo possui ocupantes ativos.",
        "details": {
            "linkedUsersCount": 15,
            "effects": {"pendingInvitationsCount": 1, "subordinatesCount": 0},
        },
    }
    assert jt.repository.get_by_id(created["id"]).is_active


def test_ExclusaoDeCargoQueNuncaEntrouEmUsoRetorna204SemCorpo(
    jt: JobTitleContractContext,
) -> None:
    created = jt.create("Recepcionista")

    response = jt.client.delete(f"/api/v1/job-titles/{created['id']}", headers=jt.headers())

    assert response.status_code == 204
    assert response.content == b""
    assert jt.client.get(f"/api/v1/job-titles/{created['id']}", headers=jt.headers()).status_code == 404


@pytest.mark.parametrize(("sectors", "linked"), [(2, 15), (2, 0), (0, 15)])
def test_ExclusaoDeCargoEmUsoRetorna409ComAsContagens(
    jt: JobTitleContractContext, sectors: int, linked: int
) -> None:
    """SPEC-010, cenarios 1.4 e 1.8: a lista de um setor ou os ocupantes bastam, e a contagem
    zerada aparece. Os convites nao bloqueiam nem aparecem na exclusao (D9)."""

    created = jt.create("Recepcionista")
    jt.usage.usage = JobTitleUsage(
        sectors_count=sectors, linked_users_count=linked, pending_invitations_count=2
    )

    response = jt.client.delete(f"/api/v1/job-titles/{created['id']}", headers=jt.headers())

    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "JOB_TITLE_IN_USE",
        "message": "O cargo está em uso e não pode ser excluído. Inative-o.",
        "details": {"sectorsCount": sectors, "linkedUsersCount": linked},
    }
    assert jt.repository.get_by_id(created["id"]) is not None


def test_CadaAcaoExigeAPermissaoPropria(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")
    job_title_id = created["id"]
    reader = jt.headers(READER_TOKEN)
    editor = jt.headers(EDITOR_TOKEN)

    forbidden = {
        "editar": (
            jt.client.put(f"/api/v1/job-titles/{job_title_id}", json={"name": "A"}, headers=reader),
            "structures.jobTitles.update",
        ),
        "ativar": (
            jt.client.post(f"/api/v1/job-titles/{job_title_id}/activate", headers=reader),
            "structures.jobTitles.update",
        ),
        "inativar": (
            jt.client.post(f"/api/v1/job-titles/{job_title_id}/inactivate", headers=reader),
            "structures.jobTitles.update",
        ),
        "excluir com permissao so de edicao": (
            jt.client.delete(f"/api/v1/job-titles/{job_title_id}", headers=editor),
            "structures.jobTitles.delete",
        ),
    }

    for name, (response, permission) in forbidden.items():
        assert response.status_code == 403, name
        assert response.json()["error"]["details"] == {"requiredPermission": permission}, name

    assert jt.repository.get_by_id(job_title_id).is_active


def test_PermissaoCondicionalAEscopoNaoAutorizaAEdicao(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")

    response = jt.client.put(
        f"/api/v1/job-titles/{created['id']}",
        json={"name": "Concierge"},
        headers=jt.headers(SCOPED_TOKEN),
    )

    assert response.status_code == 403


def test_OperacoesGeramAuditoriaERecusasNao(jt: JobTitleContractContext) -> None:
    created = jt.create("Recepcionista")
    job_title_id = created["id"]
    jt.client.put(f"/api/v1/job-titles/{job_title_id}", json={"name": "A"}, headers=jt.headers())
    jt.client.post(f"/api/v1/job-titles/{job_title_id}/inactivate", headers=jt.headers())
    jt.client.post(f"/api/v1/job-titles/{job_title_id}/inactivate", headers=jt.headers())  # 409
    jt.client.post(f"/api/v1/job-titles/{job_title_id}/activate", headers=jt.headers())
    jt.client.delete(f"/api/v1/job-titles/{job_title_id}", headers=jt.headers())

    assert [event.action for event in jt.audit.list_events()] == [
        AuditAction.JOB_TITLE_CREATED,
        AuditAction.JOB_TITLE_UPDATED,
        AuditAction.JOB_TITLE_INACTIVATED,
        AuditAction.JOB_TITLE_ACTIVATED,
        AuditAction.JOB_TITLE_DELETED,
    ]


def test_CorrelacaoRecebidaChegaAAuditoria(jt: JobTitleContractContext) -> None:
    response = jt.client.post(
        "/api/v1/job-titles",
        json={"name": "Recepcionista"},
        headers={**jt.headers(), "X-Correlation-ID": "corr-abc-1"},
    )

    assert response.status_code == 201
    assert jt.audit.list_events()[0].correlation_id == "corr-abc-1"


@pytest.mark.parametrize(
    ("method", "suffix", "expected_status"),
    [("POST", "/inactivate", 200), ("DELETE", "", 204)],
    ids=["inativar", "excluir"],
)
@pytest.mark.parametrize("on_top", [False, True], ids=["com-superior", "no-topo"])
def test_Cenarios32E33_OsCargosDeBaixoHerdamOSuperiorDoRemovido(
    jt: JobTitleContractContext, method: str, suffix: str, expected_status: int, on_top: bool
) -> None:
    """SPEC-010: os inferiores ativos nao impedem a inativacao nem a exclusao."""

    director, manager, analyst, trainee = (
        jt.create(name)["id"] for name in ("Diretor", "Gerente", "Analista", "Estagiário")
    )
    links = [(analyst, manager), (trainee, analyst)] + ([] if on_top else [(manager, director)])
    for job_title_id, parent_id in links:
        placed = jt.client.put(
            f"/api/v1/job-titles/{job_title_id}/parent",
            json={"parentJobTitleId": parent_id},
            headers=jt.headers(),
        )
        assert placed.status_code == 200, placed.text

    response = jt.client.request(
        method, f"/api/v1/job-titles/{manager}{suffix}", headers=jt.headers()
    )

    assert response.status_code == expected_status, response.text
    parents = {
        job_title_id: jt.client.get(
            f"/api/v1/job-titles/{job_title_id}", headers=jt.headers()
        ).json()["data"]["parentJobTitleId"]
        for job_title_id in (analyst, trainee)
    }
    assert parents == {analyst: None if on_top else director, trainee: analyst}
