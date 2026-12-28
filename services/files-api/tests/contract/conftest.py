from __future__ import annotations

from collections.abc import Iterator

import pytest
from files_contract_support import ContractContext, contract_context


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()
