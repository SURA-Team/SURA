"""O cliente de Estrutura do files-api contra o `org-api` de verdade (SPEC-002, T116).

Roda com `ORG_API_TEST_URL` apontando para um `org-api` em `SURA_ENV=local`, com o prefixo
publico, como `http://127.0.0.1:8010/api/v1`.
"""

from __future__ import annotations

import os

import httpx
import pytest

from files_api.infrastructure.clients import CircuitBreaker
from files_api.infrastructure.clients.internal_http import InternalHttpCaller
from files_api.infrastructure.clients.org_api_managed_units import (
    OrgApiManagedUnitsClient,
)

ORG_API_URL = os.environ.get("ORG_API_TEST_URL", "")

pytestmark = pytest.mark.skipif(
    not ORG_API_URL, reason="Defina ORG_API_TEST_URL para rodar contra o org-api."
)


@pytest.fixture
def client() -> OrgApiManagedUnitsClient:
    return OrgApiManagedUnitsClient(
        InternalHttpCaller(
            "org-api",
            httpx.Client(base_url=ORG_API_URL.rstrip("/") + "/", timeout=5),
            CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        )
    )


def test_PessoaDesconhecidaTemListasVazias(client: OrgApiManagedUnitsClient) -> None:
    units = client.get_managed_units("pessoa-que-nao-existe", "corr-t116")

    assert units.properties == frozenset()
    assert units.property_sectors == frozenset()


def test_DiretorioEConsultaPorIdentificadorConcordam(client: OrgApiManagedUnitsClient) -> None:
    directory = client.list_property_directory("corr-t116")
    assert directory, "o org-api de teste precisa de ao menos uma propriedade ativa"

    first = directory[0]
    found = client.lookup_properties([first.property_id], "corr-t116")

    assert found[first.property_id].name == first.name
    assert found[first.property_id].property_type == first.property_type
