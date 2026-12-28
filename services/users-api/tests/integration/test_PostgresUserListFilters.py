"""Filtro de situacao e busca de `listUsers` contra um PostgreSQL de verdade (SPEC-015).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes de contrato.
Conferem que a pagina e o total usam a mesma condicao (SC-004 e ADR-055, item 5).
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.user import UserStatus
from users_api.domain.user_query import UserSearch, UserStatusFilter, statuses_of
from users_api.infrastructure.database import (
    UserModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
SENT_AT = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
PENDING = statuses_of(UserStatusFilter.PENDING_INVITATION)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

# (id, e-mail, situacao, nome, convite enviado)
USERS = [
    ("adriana", "adriana.almeida@exemplo.com", "active", ("Adriana", "Almeida"), False),
    ("bia", "bia@exemplo.com", "invitation_expired", None, True),
    ("caio", "caio@exemplo.com", "registration_pending", None, True),
    ("davi", "davi@exemplo.com", "invitation_cancelled", None, True),
    ("elisa", "elisa@exemplo.com", "blocked", ("Elisa", "Nunes"), False),
    ("fabio", "fabio@exemplo.com", "inactive", ("Fábio", "Pereira"), False),
    ("joao", "joao.pereira@exemplo.com", "invited", None, True),
    # O primeiro envio nao foi concluido: ainda nao foi apresentado como criado.
    ("sem-envio", "sem.envio@exemplo.com", "invited", None, False),
]


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def directory(monkeypatch: pytest.MonkeyPatch) -> Iterator[PostgresUserDirectory]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    factory: sessionmaker[Session] = create_session_factory(
        create_database_engine(POSTGRES_URL or "")
    )
    with factory.begin() as session:
        for user_id, email, status, name, sent in USERS:
            first_name, last_name = name or (None, None)
            session.add(
                UserModel(
                    id=user_id,
                    email=email,
                    status=status,
                    first_name=first_name,
                    last_name=last_name,
                    invitation_sent_at=SENT_AT if sent else None,
                )
            )
    yield PostgresUserDirectory(factory)
    command.downgrade(_alembic(), "base")


def _found(directory: PostgresUserDirectory, search: UserSearch) -> tuple[set[str], int]:
    """Os ids achados e o total, com tudo numa pagina."""

    page = directory.list(search, offset=0, limit=50)
    return {item.user_id for item in page.items}, page.total_items


def test_ConvitePendenteTemTotalExatoEmMaisDeUmaPagina(directory: PostgresUserDirectory) -> None:
    search = UserSearch(statuses=PENDING)

    pages = [directory.list(search, offset=offset, limit=1) for offset in range(3)]

    # Sem nome, a ordem e pelo id; o convidado sem envio concluido fica de fora.
    assert [[item.user_id for item in page.items] for page in pages] == [["bia"], ["joao"], []]
    assert [page.total_items for page in pages] == [2, 2, 2]
    assert {item.status for page in pages for item in page.items} == PENDING


def test_SemSituacaoSoOsInativosFicamDeFora(directory: PostgresUserDirectory) -> None:
    assert _found(directory, UserSearch()) == (
        {"adriana", "bia", "caio", "davi", "elisa", "joao"},
        6,
    )


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (UserStatus.INACTIVE, {"fabio"}),
        (UserStatus.INVITED, {"joao"}),
        (UserStatus.INVITATION_EXPIRED, {"bia"}),
    ],
)
def test_CadaSituacaoTrazSoADela(
    directory: PostgresUserDirectory, status: UserStatus, expected: set[str]
) -> None:
    found = _found(directory, UserSearch(statuses=frozenset({status})))

    assert found == (expected, len(expected))


@pytest.mark.parametrize("text", ["pereira@", "joao", "exemplo.com"])
def test_BuscaSemOEmailNaoEncontraNemConta(directory: PostgresUserDirectory, text: str) -> None:
    assert _found(directory, UserSearch(text=text)) == (set(), 0)


def test_BuscaComOEmailEncontraPeloNomeEPeloEmail(directory: PostgresUserDirectory) -> None:
    assert _found(directory, UserSearch(text="PEREIRA@", search_email=True)) == ({"joao"}, 1)
    assert _found(directory, UserSearch(text="nunes", search_email=True)) == ({"elisa"}, 1)


def test_BuscaSeCombinaComOFiltroDeConvitePendente(directory: PostgresUserDirectory) -> None:
    search = UserSearch(text="exemplo.com", search_email=True, statuses=PENDING)

    assert _found(directory, search) == ({"bia", "joao"}, 2)
