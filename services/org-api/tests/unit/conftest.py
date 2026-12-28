from __future__ import annotations

import pytest
from property_fixtures import ServiceContext, build_context
from sector_fixtures import SectorContext, build_sector_context


@pytest.fixture
def ctx() -> ServiceContext:
    return build_context()


@pytest.fixture
def sector_ctx() -> SectorContext:
    return build_sector_context()
