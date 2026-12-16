"""Clientes do Chat contra os mocks Prism, com latencia e queda pelo Toxiproxy (T029; ADR-021).

Rodam com os mocks no ar e o Toxiproxy no layout do Compose (`infra/compose`):
`docker compose up -d toxiproxy` publica a API de controle em 8474 e os mocks de
Estrutura, Usuarios e Arquivos em 8666, 8667 e 8668. Os mocks servem as rotas sem
`/api/v1`. Defina `CHAT_TEST_TOXIPROXY_URL=http://127.0.0.1:8474` para rodar.

As operacoes internas declaram o token de servico (`security: serviceToken`), e o Prism
recusa com 401 a chamada sem `Authorization`. Por isso os clientes enviam um token de
servico de teste, como fazem com `SERVICE_CLIENT_SECRET` (T086); o Prism so confere que
ele existe.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from typing import Any

import httpx
import pytest
from sura_common.service_auth import ServiceTokenProvider

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from chat_api.infrastructure.clients.files_api_read_url import FilesApiReadUrlClient
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller
from chat_api.infrastructure.clients.org_api_structure_lookup import (
    OrgApiStructureLookupClient,
)
from chat_api.infrastructure.clients.users_api_directory import UsersApiDirectoryClient

TOXIPROXY_ENV = "CHAT_TEST_TOXIPROXY_URL"
TOXIPROXY_URL = os.environ.get(TOXIPROXY_ENV, "")
MOCK_HOST = os.environ.get("CHAT_TEST_MOCK_HOST", "127.0.0.1")
PROXIES = {
    "org-api": ("mock-org", f"http://{MOCK_HOST}:8666"),
    "users-api": ("mock-usuarios", f"http://{MOCK_HOST}:8667"),
    "files-api": ("mock-arquivos", f"http://{MOCK_HOST}:8668"),
}
AUDIENCES = {
    "org-api": "estrutura-organizacional",
    "users-api": "usuarios",
    "files-api": "arquivos",
}
TIMEOUT_SECONDS = 0.5

pytestmark = pytest.mark.skipif(
    not TOXIPROXY_URL, reason=f"Defina {TOXIPROXY_ENV} com os mocks e o Toxiproxy no ar."
)


@pytest.fixture
def toxiproxy() -> Iterator[httpx.Client]:
    """API de controle; ao fim de cada teste, religa os proxies e retira os toxics."""

    control = httpx.Client(base_url=TOXIPROXY_URL, timeout=5)
    yield control
    for proxy, _ in PROXIES.values():
        control.post(f"/proxies/{proxy}", json={"enabled": True})
        for toxic in control.get(f"/proxies/{proxy}/toxics").json():
            control.delete(f"/proxies/{proxy}/toxics/{toxic['name']}")
    control.close()


def _test_service_tokens() -> ServiceTokenProvider:
    def request_token(body: Any, correlation_id: str | None) -> Any:
        return {"data": {"serviceToken": "token-de-servico-de-teste", "expiresIn": 900}}

    return ServiceTokenProvider(
        service_id="chat",
        service_secret="segredo-de-teste-com-mais-de-32-caracteres",
        request_token=request_token,
    )


def _caller(dependency: str, *, failure_threshold: int = 5) -> InternalHttpCaller:
    _, base_url = PROXIES[dependency]
    return InternalHttpCaller(
        dependency=dependency,
        client=httpx.Client(base_url=base_url, timeout=TIMEOUT_SECONDS),
        circuit_breaker=CircuitBreaker(
            failure_threshold=failure_threshold, reset_timeout_seconds=30
        ),
        max_retries=1,
        service_tokens=_test_service_tokens(),
        audience=AUDIENCES[dependency],
    )


def _add_latency(control: httpx.Client, dependency: str, milliseconds: int) -> None:
    proxy, _ = PROXIES[dependency]
    response = control.post(
        f"/proxies/{proxy}/toxics",
        json={
            "name": "latencia",
            "type": "latency",
            "stream": "downstream",
            "attributes": {"latency": milliseconds},
        },
    )
    response.raise_for_status()


def _disable(control: httpx.Client, dependency: str) -> None:
    proxy, _ = PROXIES[dependency]
    control.post(f"/proxies/{proxy}", json={"enabled": False}).raise_for_status()


# Respostas do contrato, lidas pelos clientes


def test_lista_do_diretorio_no_formato_do_contrato(toxiproxy: httpx.Client) -> None:
    page = UsersApiDirectoryClient(_caller("users-api")).list_active(
        search=None, page=1, page_size=20, correlation_id="corr-mock"
    )
    # O `Pagination` do contrato de Usuarios nao declara minimo, e o Prism pode gerar
    # qualquer inteiro: aqui so se confere o formato.
    assert all(
        isinstance(value, int)
        for value in (page.page, page.page_size, page.total_items, page.total_pages)
    )
    for entry in page.items:
        assert entry.id and entry.status


def test_consulta_do_diretorio_por_identificador(toxiproxy: httpx.Client) -> None:
    entries = UsersApiDirectoryClient(_caller("users-api")).lookup(["user-2"], "corr-mock")
    assert entries and all(entry.id and entry.status for entry in entries)
    # `chatPermissions` do contrato de Usuarios (SPEC-023, T019): so codigos `chat.*`.
    assert all(
        code.startswith("chat.") for entry in entries for code in entry.chat_permissions
    )


def test_consulta_de_propriedades_e_cargos(toxiproxy: httpx.Client) -> None:
    client = OrgApiStructureLookupClient(_caller("org-api"))
    properties = client.lookup_properties(["property-1"], "corr-mock")
    job_titles = client.lookup_job_titles(["job-title-receptionist"], "corr-mock")
    assert properties and all(ref.name and ref.status for ref in properties)
    # O tipo da propriedade serve ao filtro de Solicitacoes (SPEC-023, T019).
    assert all(ref.type in {"headquarters", "hotel"} for ref in properties)
    assert job_titles and all(ref.name and ref.status for ref in job_titles)


def test_url_de_leitura_da_foto(toxiproxy: httpx.Client) -> None:
    url = FilesApiReadUrlClient(_caller("files-api")).issue_read_url(
        "file-1", "token-do-usuario", "corr-mock"
    )
    assert url is not None and url.startswith(("https://", "http://"))


# Latencia e queda


def test_latencia_acima_do_timeout_vira_indisponibilidade(toxiproxy: httpx.Client) -> None:
    _add_latency(toxiproxy, "users-api", 2000)
    with pytest.raises(DependencyUnavailableError):
        UsersApiDirectoryClient(_caller("users-api")).lookup(["user-2"], "corr-mock")


def test_latencia_abaixo_do_timeout_ainda_responde(toxiproxy: httpx.Client) -> None:
    _add_latency(toxiproxy, "org-api", 100)
    refs = OrgApiStructureLookupClient(_caller("org-api")).lookup_properties(
        ["property-1"], "corr-mock"
    )
    assert refs


def test_queda_abre_o_circuito_e_as_chamadas_seguintes_nem_saem(
    toxiproxy: httpx.Client,
) -> None:
    _disable(toxiproxy, "users-api")
    client = UsersApiDirectoryClient(_caller("users-api", failure_threshold=2))
    for _ in range(2):
        with pytest.raises(DependencyUnavailableError):
            client.lookup(["user-2"], "corr-mock")

    # O servico volta, mas o circuito continua aberto ate o fim do intervalo.
    toxiproxy.post("/proxies/mock-usuarios", json={"enabled": True}).raise_for_status()
    with pytest.raises(DependencyUnavailableError):
        client.lookup(["user-2"], "corr-mock")


def test_perfil_sem_estrutura_e_sem_arquivos_ainda_sai(toxiproxy: httpx.Client) -> None:
    _disable(toxiproxy, "org-api")
    _disable(toxiproxy, "files-api")
    resolver = ProfileResolver(
        users=UsersApiDirectoryClient(_caller("users-api")),
        structure=OrgApiStructureLookupClient(_caller("org-api")),
        files=FilesApiReadUrlClient(_caller("files-api")),
    )
    profiles = resolver.resolve(["user-2"], access_token="tok", correlation_id="corr-mock")
    [profile] = profiles.values()
    assert profile.job_title is None and profile.property is None and profile.photo_url is None


def test_perfil_sem_usuarios_fica_indisponivel(toxiproxy: httpx.Client) -> None:
    _disable(toxiproxy, "users-api")
    resolver = ProfileResolver(
        users=UsersApiDirectoryClient(_caller("users-api")),
        structure=OrgApiStructureLookupClient(_caller("org-api")),
        files=FilesApiReadUrlClient(_caller("files-api")),
    )
    with pytest.raises(DependencyUnavailableError):
        resolver.resolve(["user-2"], access_token=None, correlation_id="corr-mock")
