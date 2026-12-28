from __future__ import annotations

from collections.abc import Iterator

import pytest
from job_title_contract_support import (
    JobTitleContractContext,
    job_title_contract_context,
)
from property_contract_support import ContractContext, contract_context
from property_type_contract_support import TypeContractContext, type_contract_context
from structure_integration_support import IntegrationContext, integration_context


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


@pytest.fixture
def jt() -> Iterator[JobTitleContractContext]:
    yield from job_title_contract_context()


@pytest.fixture
def pt() -> Iterator[TypeContractContext]:
    yield from type_contract_context()


@pytest.fixture
def integ() -> Iterator[IntegrationContext]:
    yield from integration_context()
