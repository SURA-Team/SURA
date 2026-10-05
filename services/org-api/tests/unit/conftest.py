from __future__ import annotations

import pytest
from property_fixtures import ServiceContext, build_context


@pytest.fixture
def ctx() -> ServiceContext:
    return build_context()
