"""CNPJ com letras e unicidade contra um PostgreSQL de verdade (SPEC-021, historia 1, cenario 4).

O CNPJ passa pelo schema HTTP, que o grava em maiusculas, e a unicidade do banco trata
`12abc34501de35` e `12ABC34501DE35` como a mesma propriedade. Roda so quando
ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from history_support import history_recorder
from invitation_cancellation_support import build_cancellations
from sqlalchemy import text

from org_api.api.schemas.property import PropertyInput
from org_api.application.errors import PropertyAlreadyExistsError
from org_api.application.property_service import PropertyService
from org_api.domain.permissions import PROPERTIES_CREATE, GrantedPermission, Principal
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import (
    PROPERTY_CODE_SEQUENCE_NAME,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresCodeSequence,
    PostgresPropertyRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

ADMIN = Principal(user_id="user-1", permissions=(GrantedPermission(PROPERTIES_CREATE),))


class _NoCollaborators:
    def count_active_collaborators(self, property_ids):  # type: ignore[no-untyped-def]
        return {property_id: 0 for property_id in property_ids}


class _NoPhotos:
    def resolve_read_url(self, file_id: str) -> None:
        return None

    def link(self, file_id: str, property_id: str) -> None:
        return None

    def unlink(self, file_id: str, property_id: str) -> None:
        return None


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[object]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _service(engine) -> PropertyService:  # type: ignore[no-untyped-def]
    session_factory = create_session_factory(engine)

    return PropertyService(
        repository=PostgresPropertyRepository(session_factory),
        code_sequence=PostgresCodeSequence(session_factory, PROPERTY_CODE_SEQUENCE_NAME),
        collaborator_counter=_NoCollaborators(),
        audit_trail=InMemoryAuditTrail(),
        history_recorder=history_recorder(),
        photo_url_resolver=_NoPhotos(),
        photo_file_links=_NoPhotos(),
        cancellations=build_cancellations(),
    )


def _input(name: str, document: str) -> PropertyInput:
    return PropertyInput.model_validate(
        {
            "name": name,
            "document": document,
            "type": "hotel",
            "zipCode": "80000100",
            "stateCode": "PR",
            "city": "Curitiba",
            "addressLine": "Rua A, 1",
            "managers": [{"id": "user-10", "primary": True}],
        }
    )


def test_CnpjComLetrasMinusculasEMaiusculasEAMesmaPropriedade(banco) -> None:  # type: ignore[no-untyped-def]
    service = _service(banco)

    service.create(ADMIN, _input("Hotel A", "12abc34501de35").to_domain())
    with pytest.raises(PropertyAlreadyExistsError):
        service.create(ADMIN, _input("Hotel B", "12ABC34501DE35").to_domain())

    with banco.connect() as connection:
        stored = connection.execute(text("SELECT document FROM properties")).scalars().all()
    assert stored == ["12ABC34501DE35"]
