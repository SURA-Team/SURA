"""Testes de integracao do auth-api contra um Redis de verdade (SPEC-003, R10).

Rodam so quando AUTH_TEST_REDIS_URL aponta para um Redis descartavel, por exemplo:

    docker run --rm -d -p 56379:6379 redis:7
    AUTH_TEST_REDIS_URL=redis://127.0.0.1:56379/15 python -m pytest tests/integration

Sem a variavel, os testes que usam `redis_client` sao pulados. As chaves `auth-api:*` sao
apagadas antes e depois de cada teste; nenhuma outra chave do banco e tocada.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from typing import Any

import pytest

AUTH_TEST_REDIS_URL_ENV = "AUTH_TEST_REDIS_URL"
AUTH_API_KEY_PATTERN = "auth-api:*"


def _delete_auth_api_keys(client: Any) -> None:
    keys = list(client.scan_iter(match=AUTH_API_KEY_PATTERN, count=500))

    if keys:
        client.delete(*keys)


@pytest.fixture
def redis_client() -> Iterator[Any]:
    """Cliente do Redis de teste, com as chaves do auth-api limpas antes e depois."""

    redis_url = os.environ.get(AUTH_TEST_REDIS_URL_ENV, "").strip()

    if not redis_url:
        pytest.skip(f"Defina {AUTH_TEST_REDIS_URL_ENV} para rodar contra um Redis de verdade.")

    from redis import Redis

    client = Redis.from_url(redis_url, decode_responses=True)
    _delete_auth_api_keys(client)

    try:
        yield client
    finally:
        _delete_auth_api_keys(client)
        client.close()
