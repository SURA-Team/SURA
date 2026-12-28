"""A fixture `redis_client` limpa so as chaves do auth-api (SPEC-003, T001)."""

from __future__ import annotations

from typing import Any


def test_FixtureComecaSemChavesDoAuthApiEPreservaAsDemais(redis_client: Any) -> None:
    assert list(redis_client.scan_iter(match="auth-api:*")) == []

    redis_client.set("auth-api:spec-003:teste", "1", ex=60)
    redis_client.set("outro-servico:spec-003:teste", "1", ex=60)

    assert redis_client.get("auth-api:spec-003:teste") == "1"
    # A limpeza da fixture nao pode apagar chave de outro servico.
    redis_client.delete("outro-servico:spec-003:teste")
