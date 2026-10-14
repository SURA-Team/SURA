from __future__ import annotations

from collections.abc import Iterator

import pytest
from property_contract_support import ContractContext, contract_context
from property_type_contract_support import TypeContractContext, type_contract_context


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


@pytest.fixture
def pt() -> Iterator[TypeContractContext]:
    yield from type_contract_context()
