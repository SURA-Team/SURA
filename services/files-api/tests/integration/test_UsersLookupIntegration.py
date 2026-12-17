"""Consulta de nomes contra o mock do contrato de Usuarios (SPEC-001, R6; T082; ADR-021).

Rodam com `FILES_TEST_USERS_MOCK_URL` apontando para o `mock-usuarios` do Compose
(`infra/compose`), direto ou pelo Toxiproxy, por exemplo `http://127.0.0.1:8667`. O mock
serve as rotas sem `/api/v1`.

A operacao interna declara o token de servico (`security: serviceToken`), e o Prism pode
recusar a chamada sem `Authorization`; por isso o cliente envia um token de teste, como
faz com `SERVICE_CLIENT_SECRET`.
"""

from __future__ import annotations

import os

import httpx
import pytest
from sura_common.service_auth import ServiceTokenProvider

from files_api.infrastructure.clients import CircuitBreaker, UsersApiLookupClient
from files_api.infrastructure.clients.service_token import SERVICE_ID

MOCK_URL = os.environ.get("FILES_TEST_USERS_MOCK_URL", "")

pytestmark = pytest.mark.skipif(
    not MOCK_URL,
    reason="Defina FILES_TEST_USERS_MOCK_URL com o mock de Usuarios de pe para rodar.",
)


def _client(base_url: str = MOCK_URL) -> UsersApiLookupClient:
    return UsersApiLookupClient(
        client=httpx.Client(base_url=base_url, timeout=5),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        service_tokens=ServiceTokenProvider(
            service_id=SERVICE_ID,
            service_secret="segredo-de-teste-com-mais-de-32-caracteres",
            request_token=lambda body, correlation_id: {
                "data": {"serviceToken": "token-de-teste", "expiresIn": 900}
            },
        ),
    )


def test_ARespostaDoContratoTrazNomes() -> None:
    # O mock devolve o exemplo do contrato, com ao menos um usuario com nome.
    names = _client().names_by_id(["user-10", "user-2"], "corr-mock-1")

    assert names
    assert all(isinstance(name, str) and name for name in names.values())


def test_CemIdentificadoresCabemNaUrl() -> None:
    assert _client().names_by_id([f"{index:064}" for index in range(100)], "corr-mock-2")


def test_PedidoForaDoContratoDevolveSemNomes() -> None:
    # O identificador acima de 64 caracteres e recusado com 400, e a consulta nao falha.
    assert _client().names_by_id(["u" * 65], "corr-mock-3") == {}


def test_ServicoForaDoArDevolveSemNomes() -> None:
    assert _client("http://127.0.0.1:9").names_by_id(["user-10"], "corr-mock-4") == {}
