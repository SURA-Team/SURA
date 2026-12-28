"""Clientes de cargos (Estrutura) e de fotos (Arquivos) com `httpx.MockTransport` (T056)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from tasks_api.infrastructure.clients.files_api_read_url import FilesApiReadUrlClient
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller
from tasks_api.infrastructure.clients.org_api_job_titles import OrgApiJobTitlesClient

Handler = Callable[[httpx.Request], httpx.Response]


def _caller(name: str, handler: Handler) -> InternalHttpCaller:
    return InternalHttpCaller(
        dependency=name,
        client=httpx.Client(
            base_url=f"http://{name}.local/api/v1/", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=0,
    )


# Cargos


def test_cargos_por_identificador() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        items = [{"id": "j-1", "name": "Camareira", "status": "active"}]
        return httpx.Response(200, json={"success": True, "data": {"items": items}})

    [ref] = OrgApiJobTitlesClient(_caller("org-api", handler)).lookup(["j-1", "j-1"], "c-1")

    assert seen[0].url.path == "/api/v1/job-titles/lookup"
    assert seen[0].url.params.get_list("id") == ["j-1"]
    assert (ref.id, ref.name, ref.status) == ("j-1", "Camareira", "active")


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        httpx.Response(200, json={"success": True, "data": {"items": [{"id": "j-1"}]}}),
    ],
    ids=["500", "item-sem-nome"],
)
def test_cargos_com_falha_viram_indisponibilidade(response: httpx.Response) -> None:
    client = OrgApiJobTitlesClient(_caller("org-api", lambda request: response))

    with pytest.raises(DependencyUnavailableError):
        client.lookup(["j-1"], None)


# Fotos


def test_foto_com_url_assinada_e_token_do_usuario() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        url = "https://arquivos.exemplo/assinada/abc"
        return httpx.Response(200, json={"success": True, "data": {"url": url}})

    url = FilesApiReadUrlClient(_caller("files-api", handler)).issue_read_url(
        "f-1", "token-do-usuario", "c-1"
    )

    assert url == "https://arquivos.exemplo/assinada/abc"
    assert seen[0].url.path == "/api/v1/files/f-1/read-url"
    # Sem token de servico (local e test), o do usuario vai em `Authorization`.
    assert seen[0].headers["Authorization"] == "Bearer token-do-usuario"


@pytest.mark.parametrize("status_code", [404, 409, 400])
def test_foto_sem_conteudo_sai_sem_url(status_code: int) -> None:
    client = FilesApiReadUrlClient(
        _caller("files-api", lambda request: httpx.Response(status_code))
    )

    assert client.issue_read_url("f-1", None, None) is None


def test_foto_codifica_o_identificador_como_um_segmento() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(404)

    FilesApiReadUrlClient(_caller("files-api", handler)).issue_read_url("../users", None, None)

    assert seen[0].url.raw_path == b"/api/v1/files/%2E%2E%2Fusers/read-url"


def test_foto_com_arquivos_fora_do_ar_vira_indisponibilidade() -> None:
    client = FilesApiReadUrlClient(_caller("files-api", lambda request: httpx.Response(503)))

    with pytest.raises(DependencyUnavailableError):
        client.issue_read_url("f-1", None, None)
