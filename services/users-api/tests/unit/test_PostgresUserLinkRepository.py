"""Vinculos e contagens de colaboradores por propriedade (TASK-USER-003)."""

from __future__ import annotations

import pytest
from sqlalchemy.pool import StaticPool

from users_api.domain.user import UserLink
from users_api.infrastructure.database import (
    Base,
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)

# (id, situacao, nome, sobrenome, propriedade do vinculo)
USERS = [
    ("u-ana", "active", "Ana", "Souza", "property-1"),
    ("u-bia", "blocked", "Beatriz", "Lima", "property-1"),
    ("u-zeca", "registration_pending", None, None, "property-1"),
    ("u-abel", "registration_pending", None, None, "property-1"),
    ("u-ivo", "inactive", "Ivo", "Nunes", "property-1"),
    ("u-convidado", "invited", None, None, "property-1"),
    ("u-expirado", "invitation_expired", None, None, "property-1"),
    ("u-cancelado", "invitation_cancelled", None, None, "property-1"),
    ("u-otavio", "active", "Otavio", "Reis", "property-2"),
    ("u-sem-vinculo", "active", "Sem", "Vinculo", None),
]


@pytest.fixture
def repository() -> PostgresUserLinkRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)

    with factory.begin() as session:
        for user_id, status, first_name, last_name, _ in USERS:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name=first_name,
                    last_name=last_name,
                )
            )
        session.flush()
        for user_id, *_, property_id in USERS:
            if property_id:
                session.add(
                    UserOfficialLinkModel(
                        user_id=user_id,
                        property_id=property_id,
                        sector_id=f"sector-{user_id}",
                        job_title_id=f"job-title-{user_id}",
                    )
                )

    return PostgresUserLinkRepository(factory)


def test_ListaSoColaboradoresPorNomeEOsSemNomePorUltimo(repository) -> None:
    page = repository.list_by_property("property-1", offset=0, limit=20)

    assert [link.user_id for link in page.items] == ["u-ana", "u-bia", "u-abel", "u-zeca"]
    assert page.total_items == 4
    assert page.items[0] == UserLink(
        user_id="u-ana",
        name="Ana Souza",
        email="u-ana@exemplo.com",
        sector_id="sector-u-ana",
        job_title_id="job-title-u-ana",
    )
    assert page.items[2].name is None


def test_PaginaPorDeslocamentoSemMudarOTotal(repository) -> None:
    page = repository.list_by_property("property-1", offset=1, limit=2)

    assert [link.user_id for link in page.items] == ["u-bia", "u-abel"]
    assert page.total_items == 4


def test_ContagemUsaOMesmoCriterioDaListaEZeroParaPropriedadeSemColaborador(repository) -> None:
    counts = repository.count_by_properties(["property-2", "property-1", "property-x"])

    # Colaboradores e convites pendentes (SPEC-010, FR-010).
    assert counts == {"property-2": (1, 0), "property-1": (4, 2), "property-x": (0, 0)}
    assert counts["property-1"][0] == repository.list_by_property("property-1", 0, 20).total_items
    assert repository.list_by_property("property-x", 0, 20).items == ()


@pytest.mark.parametrize(
    ("first_name", "last_name", "expected"),
    [("Paula", None, "Paula"), (None, "Prado", "Prado"), ("Paula", "", "Paula"), ("", "", None)],
)
def test_NomeParcialMostraOQueExisteESoSemNenhumCampoFicaSemNome(
    repository, first_name, last_name, expected
) -> None:
    with repository._session_factory.begin() as session:
        session.add(
            UserModel(
                id="u-parcial",
                email="u-parcial@exemplo.com",
                status="active",
                first_name=first_name,
                last_name=last_name,
            )
        )
        session.flush()
        session.add(
            UserOfficialLinkModel(
                user_id="u-parcial",
                property_id="property-1",
                sector_id="sector-u-parcial",
                job_title_id="job-title-u-parcial",
            )
        )

    page = repository.list_by_property("property-1", offset=0, limit=50)
    link = next(item for item in page.items if item.user_id == "u-parcial")

    assert link.name == expected
