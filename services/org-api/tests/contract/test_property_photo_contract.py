"""Contrato HTTP da foto da propriedade e criterios de aceite da TASK-ORG-001 e da TASK-ORG-022 (ADR-015)."""

from __future__ import annotations

import httpx
from property_contract_support import (
    ContractContext,
    photo_url_for,
    property_body,
    property_update_body,
)

from org_api.api.dependencies import (
    get_files_api_client,
    get_files_api_links_client,
    get_photo_file_links,
    get_photo_url_resolver,
)
from org_api.infrastructure.clients import (
    CircuitBreaker,
    FilesApiPhotoFileLinksClient,
    FilesApiReadUrlClient,
)
from org_api.main import app


def test_CadastroComPhotoFileIdGuardaEDevolveAPhotoUrl(api: ContractContext) -> None:
    created = api.create(photoFileId="file-001", photoDescription="Fachada da unidade")

    assert created["photoFileId"] == "file-001"
    assert created["photoUrl"] == photo_url_for("file-001")
    assert created["photoDescription"] == "Fachada da unidade"
    stored = api.repository.get_by_id(created["id"])
    assert stored is not None
    assert stored.data.photo_file_id == "file-001"

    detail = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert detail.status_code == 200
    assert detail.json()["data"]["photoUrl"] == photo_url_for("file-001")


def test_CadastroSemPhotoFileIdEAceitoESaiSemPhotoUrl(api: ContractContext) -> None:
    created = api.create()

    assert "photoFileId" not in created
    assert "photoUrl" not in created
    assert api.files.calls == []


def test_CadastroComPhotoUrlNaEntradaRetorna400(api: ContractContext) -> None:
    response = api.client.post(
        "/api/v1/properties",
        json=property_body(photoUrl="https://exemplo.com/foto.jpg"),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "photoUrl"}
    assert api.repository.list_selectable() == ()


def test_EdicaoComPhotoUrlNaEntradaRetorna400(api: ContractContext) -> None:
    created = api.create(photoFileId="file-001")

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(photoUrl="https://exemplo.com/outra.jpg"),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "photoUrl"}


def test_EdicaoComNovoPhotoFileIdDevolveANovaPhotoUrl(api: ContractContext) -> None:
    created = api.create(photoFileId="file-001")

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(photoFileId="file-002"),
        headers=api.headers(),
    )

    assert response.status_code == 200
    assert response.json()["data"]["photoFileId"] == "file-002"
    assert response.json()["data"]["photoUrl"] == photo_url_for("file-002")


def test_ListagemComServicoDeArquivosIndisponivelRespondeSemPhotoUrl(
    api: ContractContext,
) -> None:
    api.create(photoFileId="file-001")
    api.create(document="11222333000181", photoFileId="file-002")
    api.files.available = False

    response = api.client.get("/api/v1/properties", headers=api.headers())

    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert len(items) == 2
    assert all("photoUrl" not in item for item in items)
    assert {item["photoFileId"] for item in items} == {"file-001", "file-002"}


def test_DetalheComServicoDeArquivosIndisponivelRespondeSemPhotoUrl(
    api: ContractContext,
) -> None:
    created = api.create(photoFileId="file-001")
    api.files.available = False

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 200
    assert response.json()["data"]["photoFileId"] == "file-001"
    assert "photoUrl" not in response.json()["data"]


def test_ListagemComOClienteRealEArquivosForaDoArRespondeEAbreOCircuito(
    api: ContractContext,
) -> None:
    api.create(photoFileId="file-001")
    attempts: list[str] = []

    def files_down(request: httpx.Request) -> httpx.Response:
        attempts.append(request.url.path)
        raise httpx.ConnectError("Servico de Arquivos fora do ar", request=request)

    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30)
    files_client = FilesApiReadUrlClient(
        client=httpx.Client(
            base_url="http://files-api/api/v1",
            transport=httpx.MockTransport(files_down),
        ),
        circuit_breaker=breaker,
    )
    app.dependency_overrides.pop(get_photo_url_resolver)
    app.dependency_overrides[get_files_api_client] = lambda: files_client

    for _ in range(3):
        response = api.client.get("/api/v1/properties", headers=api.headers())

        assert response.status_code == 200
        [item] = response.json()["data"]["items"]
        assert item["photoFileId"] == "file-001"
        assert "photoUrl" not in item

    assert breaker.is_open
    # Duas listagens com retentativa chegam ao servico; a terceira encontra o circuito aberto.
    assert attempts == ["/api/v1/files/file-001/read-url"] * 4


def test_ListagemComUmPhotoFileIdRecusadoResolveAsDemaisFotos(
    api: ContractContext,
) -> None:
    # A listagem ordena pelo nome: a propriedade com o identificador recusado vem primeiro.
    api.create(name="Rede Andrade Araucaria", photoFileId="id-invalido")
    api.create(name="Rede Andrade Curitiba", document="11222333000181", photoFileId="file-002")
    attempts: list[str] = []

    def files_api(request: httpx.Request) -> httpx.Response:
        attempts.append(request.url.path)
        if request.url.path == "/api/v1/files/id-invalido/read-url":
            return httpx.Response(
                400,
                json={"success": False, "error": {"code": "VALIDATION_ERROR"}},
            )
        return httpx.Response(
            200,
            json={"success": True, "data": {"url": photo_url_for("file-002")}},
        )

    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    files_client = FilesApiReadUrlClient(
        client=httpx.Client(
            base_url="http://files-api/api/v1",
            transport=httpx.MockTransport(files_api),
        ),
        circuit_breaker=breaker,
    )
    app.dependency_overrides.pop(get_photo_url_resolver)
    app.dependency_overrides[get_files_api_client] = lambda: files_client

    response = api.client.get("/api/v1/properties", headers=api.headers())

    assert response.status_code == 200
    items = {item["photoFileId"]: item for item in response.json()["data"]["items"]}
    assert "photoUrl" not in items["id-invalido"]
    assert items["file-002"]["photoUrl"] == photo_url_for("file-002")
    # O identificador recusado nao interrompe a resolucao das demais fotos.
    assert attempts == [
        "/api/v1/files/id-invalido/read-url",
        "/api/v1/files/file-002/read-url",
    ]
    assert not breaker.is_open


# TASK-ORG-022: vinculo da foto no Servico de Arquivos (`linkFile` e `unlinkFile`).


def test_CadastroComFotoRegistraOVinculoDaPropriedade(api: ContractContext) -> None:
    created = api.create(photoFileId="file-001")

    assert api.links.calls == [("link", "file-001", created["id"])]


def test_EdicaoQueTrocaAFotoVinculaANovaEDesvinculaAAnterior(api: ContractContext) -> None:
    created = api.create(photoFileId="file-001")
    api.links.calls.clear()

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(photoFileId="file-002"),
        headers=api.headers(),
    )

    assert response.status_code == 200
    assert api.links.calls == [
        ("link", "file-002", created["id"]),
        ("unlink", "file-001", created["id"]),
    ]


def test_EdicaoQueRetiraAFotoDesvinculaAAnterior(api: ContractContext) -> None:
    created = api.create(photoFileId="file-001")
    api.links.calls.clear()

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(),
        headers=api.headers(),
    )

    assert response.status_code == 200
    assert "photoFileId" not in response.json()["data"]
    assert api.links.calls == [("unlink", "file-001", created["id"])]


def test_EdicaoSemMudarAFotoNaoChamaOServicoDeArquivos(api: ContractContext) -> None:
    created = api.create(photoFileId="file-001")
    api.links.calls.clear()

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(photoFileId="file-001", name="Rede Andrade Centro"),
        headers=api.headers(),
    )

    assert response.status_code == 200
    assert api.links.calls == []


def test_CadastroComArquivoInexistenteRespondeSucessoEAuditaAFalha(
    api: ContractContext,
) -> None:
    api.links.missing_files.add("file-removido")

    response = api.client.post(
        "/api/v1/properties",
        json=property_body(photoFileId="file-removido"),
        headers=api.headers(),
    )

    assert response.status_code == 201
    created = response.json()["data"]
    assert created["photoFileId"] == "file-removido"
    assert api.repository.get_by_id(created["id"]) is not None
    [failure] = [event for event in api.audit.list_events() if not event.success]
    assert failure.action.value == "PropertyPhotoLinkFailed"
    assert failure.metadata == {"fileId": "file-removido", "reason": "file_not_found"}


def test_EdicaoComServicoDeArquivosForaDoArRespondeSucesso(api: ContractContext) -> None:
    created = api.create(photoFileId="file-001")
    api.links.available = False

    response = api.client.put(
        f"/api/v1/properties/{created['id']}",
        json=property_update_body(photoFileId="file-002"),
        headers=api.headers(),
    )

    assert response.status_code == 200
    assert response.json()["data"]["photoFileId"] == "file-002"


def test_VinculoComOClienteRealEArquivosForaDoArSalvaEAbreOCircuito(
    api: ContractContext,
) -> None:
    attempts: list[str] = []

    def files_down(request: httpx.Request) -> httpx.Response:
        attempts.append(request.method)
        raise httpx.ConnectError("Servico de Arquivos fora do ar", request=request)

    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30)
    links_client = FilesApiPhotoFileLinksClient(
        client=httpx.Client(
            base_url="http://files-api/api/v1",
            transport=httpx.MockTransport(files_down),
        ),
        circuit_breaker=breaker,
        max_retries=0,
    )
    app.dependency_overrides.pop(get_photo_file_links)
    app.dependency_overrides[get_files_api_links_client] = lambda: links_client

    for index in range(3):
        response = api.client.post(
            "/api/v1/properties",
            json=property_body(document=DOCUMENTS[index], photoFileId=f"file-{index}"),
            headers=api.headers(),
        )

        assert response.status_code == 201
        assert response.json()["data"]["photoFileId"] == f"file-{index}"

    assert breaker.is_open
    assert attempts == ["PUT", "PUT"]


# CNPJs validos e distintos para os cadastros seguidos.
DOCUMENTS = ("46905193000120", "11222333000181", "11444777000161")
