"""`getSectorJobTitles` e `replaceSectorJobTitles` (TASK-ORG-010, FEAT-ORG-004).

Usam a ligacao real dos servicos: so a Auth API, a auditoria e os repositorios sao
substituidos (veja `structure_integration_support`).
"""

from __future__ import annotations

from structure_integration_support import IntegrationContext


def _ids(response) -> list[str]:  # type: ignore[no-untyped-def]
    return [item["id"] for item in response.json()["data"]["jobTitles"]]


def test_SetorSemCargoDevolveListaVaziaComETag(integ: IntegrationContext) -> None:
    sector = integ.create_sector()

    response = integ.get_sector_job_titles(sector["id"])

    assert response.status_code == 200, response.text
    assert response.json()["data"] == {"sectorId": sector["id"], "jobTitles": []}
    assert response.headers["ETag"] == '"v1"'


def test_CargoAtivoVinculadoASetorAtivoApareceNaListaDoSetor(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    job_title = integ.create_job_title("Recepcionista")

    response = integ.replace_sector_job_titles(sector["id"], [job_title["id"]])

    assert response.status_code == 200, response.text
    assert response.headers["ETag"] == '"v2"'
    [item] = response.json()["data"]["jobTitles"]
    assert item == {
        "id": job_title["id"],
        "code": job_title["code"],
        "name": "Recepcionista",
        "status": "active",
    }
    assert _ids(integ.get_sector_job_titles(sector["id"])) == [job_title["id"]]


def test_VinculoASetorInativoERecusadoCom409(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    job_title = integ.create_job_title("Recepcionista")
    assert integ.inactivate_sector(sector["id"]).status_code == 200

    response = integ.replace_sector_job_titles(sector["id"], [job_title["id"]])

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SECTOR_ALREADY_INACTIVE"
    assert _ids(integ.get_sector_job_titles(sector["id"])) == []


def test_VinculoDeCargoInativoERecusadoCom400(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    active = integ.create_job_title("Recepcionista")
    inactive = integ.create_job_title("Concierge")
    assert integ.inactivate_job_title(inactive["id"]).status_code == 200

    response = integ.replace_sector_job_titles(sector["id"], [active["id"], inactive["id"]])

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "jobTitleIds"}
    assert _ids(integ.get_sector_job_titles(sector["id"])) == []


def test_CargoInexistenteERecusadoCom400(integ: IntegrationContext) -> None:
    sector = integ.create_sector()

    response = integ.replace_sector_job_titles(sector["id"], ["job-title-que-nao-existe"])

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "jobTitleIds"}


def test_AlteracaoDoVinculoGeraEventoDeAuditoria(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    job_title = integ.create_job_title("Recepcionista")

    integ.replace_sector_job_titles(sector["id"], [job_title["id"]])

    events = [
        event
        for event in integ.audit.list_events()
        if event.action.value == "SectorJobTitlesReplaced"
    ]
    assert [(event.resource_type, event.resource_id) for event in events] == [
        ("sector", sector["id"])
    ]


def test_MesmoCargoNaListaDeDoisSetoresERepetidoGravadoUmaVez(integ: IntegrationContext) -> None:
    reception = integ.create_sector("Recepção")
    lobby = integ.create_sector("Lobby")
    job_title = integ.create_job_title("Recepcionista")

    first = integ.replace_sector_job_titles(reception["id"], [job_title["id"], job_title["id"]])
    second = integ.replace_sector_job_titles(lobby["id"], [job_title["id"]])

    assert (first.status_code, second.status_code) == (200, 200)
    assert _ids(first) == [job_title["id"]]
    assert _ids(second) == [job_title["id"]]


def test_SemIfMatchRetorna428EComVersaoDesatualizada412(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    job_title = integ.create_job_title("Recepcionista")
    integ.replace_sector_job_titles(sector["id"], [job_title["id"]])

    missing = integ.replace_sector_job_titles(sector["id"], [], if_match=None)
    stale = integ.replace_sector_job_titles(sector["id"], [], if_match='"v1"')

    assert missing.status_code == 428
    assert stale.status_code == 412
    assert _ids(integ.get_sector_job_titles(sector["id"])) == [job_title["id"]]


def test_SetorInexistenteRetorna404(integ: IntegrationContext) -> None:
    assert integ.get_sector_job_titles("sector-que-nao-existe").status_code == 404
    response = integ.replace_sector_job_titles("sector-que-nao-existe", [], if_match='"v1"')
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SECTOR_NOT_FOUND"


def test_CorpoComCampoDesconhecidoRetorna400(integ: IntegrationContext) -> None:
    sector = integ.create_sector()

    response = integ.client.put(
        f"/api/v1/sectors/{sector['id']}/job-titles",
        json={"jobTitleIds": [], "roleIds": []},
        headers={**integ.headers, "If-Match": '"v1"'},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_DetalheDoSetorTrazOsCargosVinculados(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    job_title = integ.create_job_title("Recepcionista")
    integ.replace_sector_job_titles(sector["id"], [job_title["id"]])

    detail = integ.get_sector(sector["id"]).json()["data"]

    assert detail["jobTitles"] == [
        {"id": job_title["id"], "code": job_title["code"], "name": "Recepcionista", "status": "active"}
    ]


def test_DetalheDoSetorSemCargoTrazListaVaziaEAListagemNaoTrazOCampo(
    integ: IntegrationContext,
) -> None:
    sector = integ.create_sector()

    detail = integ.get_sector(sector["id"]).json()["data"]
    listing = integ.client.get("/api/v1/sectors", headers=integ.headers).json()["data"]

    assert detail["jobTitles"] == []
    assert all("jobTitles" not in item for item in listing["items"])


def test_ExclusaoDeCargoNaListaDeUmSetorRetorna409JobTitleInUse(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    job_title = integ.create_job_title("Recepcionista")
    integ.replace_sector_job_titles(sector["id"], [job_title["id"]])

    response = integ.client.delete(f"/api/v1/job-titles/{job_title['id']}", headers=integ.headers)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "JOB_TITLE_IN_USE"
    assert response.json()["error"]["details"]["sectorsCount"] == 1


def test_CargoRetiradoDeTodasAsListasPodeSerExcluido(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    job_title = integ.create_job_title("Recepcionista")
    integ.replace_sector_job_titles(sector["id"], [job_title["id"]])
    integ.replace_sector_job_titles(sector["id"], [])

    response = integ.client.delete(f"/api/v1/job-titles/{job_title['id']}", headers=integ.headers)

    assert response.status_code == 204


def test_CargoInativadoDepoisDeEntrarNaListaNaoImpedeEditarALista(
    integ: IntegrationContext,
) -> None:
    sector = integ.create_sector()
    old = integ.create_job_title("Recepcionista")
    new = integ.create_job_title("Concierge")
    integ.replace_sector_job_titles(sector["id"], [old["id"]])
    assert integ.inactivate_job_title(old["id"]).status_code == 200

    response = integ.replace_sector_job_titles(sector["id"], [old["id"], new["id"]])

    assert response.status_code == 200, response.text
    assert [item["status"] for item in response.json()["data"]["jobTitles"]] == [
        "inactive",
        "active",
    ]
