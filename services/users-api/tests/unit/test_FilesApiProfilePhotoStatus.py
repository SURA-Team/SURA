"""Cliente da situacao da foto de perfil por `issueFileReadUrl` (SPEC-017, T060).

200 -> `approved`, 409 -> `verifying`, 404 -> `rejected`; 400, 5xx, rede, circuito aberto
e token de servico indisponivel -> sem situacao (data-model, secao 2).
"""

from __future__ import annotations

import httpx
import pytest
from sura_common.service_auth import ServiceTokenUnavailableError

from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.files_api_profile_photo_status import (
    FILES_AUDIENCE,
    FilesApiProfilePhotoStatusClient,
)


class FakeServiceTokens:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.audiences: list[str] = []
        self.invalidated: list[str] = []

    def token_for(self, audience: str, correlation_id: str | None) -> str:
        del correlation_id
        self.audiences.append(audience)
        if self.error is not None:
            raise self.error
        return "token-de-servico"

    def invalidate(self, audience: str) -> None:
        self.invalidated.append(audience)


def _client(
    handler,
    *,
    service_tokens: FakeServiceTokens | None = None,
    breaker: CircuitBreaker | None = None,
    max_retries: int = 1,
) -> FilesApiProfilePhotoStatusClient:
    return FilesApiProfilePhotoStatusClient(
        client=httpx.Client(
            base_url="http://files.test/api/v1/", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=breaker
        or CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=max_retries,
        env="test",
        service_tokens=service_tokens,
    )


def _status(client: FilesApiProfilePhotoStatusClient, file_id: str = "file-1") -> str | None:
    return client.for_request("token-do-usuario", "corr-1").status(file_id)


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [(200, "approved"), (409, "verifying"), (404, "rejected"), (400, None)],
)
def test_resposta_do_arquivos_vira_a_situacao(status_code: int, expected: str | None) -> None:
    client = _client(lambda request: httpx.Response(status_code, json={}))

    assert _status(client) == expected


def test_chama_a_rota_de_leitura_com_o_token_do_usuario_e_a_correlacao() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={})

    _status(_client(handler))

    [request] = requests
    assert request.method == "GET"
    assert request.url.path == "/api/v1/files/file-1/read-url"
    assert request.headers["Authorization"] == "Bearer token-do-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_com_token_de_servico_o_do_usuario_vai_em_x_forwarded_authorization() -> None:
    requests: list[httpx.Request] = []
    tokens = FakeServiceTokens()

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(409, json={})

    assert _status(_client(handler, service_tokens=tokens)) == "verifying"

    [request] = requests
    assert request.headers["Authorization"] == "Bearer token-de-servico"
    assert request.headers["X-Forwarded-Authorization"] == "Bearer token-do-usuario"
    assert tokens.audiences == [FILES_AUDIENCE]


def test_identificador_com_barras_e_pontos_fica_num_so_segmento() -> None:
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.raw_path.decode())
        return httpx.Response(200, json={})

    _status(_client(handler), "../users")

    assert paths == ["/api/v1/files/%2E%2E%2Fusers/read-url"]


def test_5xx_tenta_de_novo_e_sem_resposta_boa_fica_sem_situacao() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503, json={})

    assert _status(_client(handler, max_retries=1)) is None
    assert len(calls) == 2


def test_5xx_seguido_de_200_devolve_a_situacao() -> None:
    responses = iter([httpx.Response(502, json={}), httpx.Response(200, json={})])

    assert _status(_client(lambda request: next(responses))) == "approved"


def test_falha_de_rede_fica_sem_situacao() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sem rede", request=request)

    assert _status(_client(handler)) is None


def test_circuito_aberto_nao_chama_o_arquivos() -> None:
    calls: list[int] = []
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=60)

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500, json={})

    client = _client(handler, breaker=breaker, max_retries=0)
    assert _status(client) is None
    assert _status(client) is None

    assert len(calls) == 1


def test_token_de_servico_indisponivel_fica_sem_situacao_sem_chamar() -> None:
    calls: list[int] = []
    tokens = FakeServiceTokens(error=ServiceTokenUnavailableError(status_code=503))

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(200, json={})

    assert _status(_client(handler, service_tokens=tokens)) is None
    assert calls == []


def test_401_com_token_de_servico_descarta_o_token_guardado() -> None:
    tokens = FakeServiceTokens()

    client = _client(lambda request: httpx.Response(401, json={}), service_tokens=tokens)

    assert _status(client) is None
    assert tokens.invalidated == [FILES_AUDIENCE]
