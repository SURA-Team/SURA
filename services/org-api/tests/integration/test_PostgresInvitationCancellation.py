"""Cancelamento dos convites dentro da transacao, num PostgreSQL de verdade (SPEC-010, T046).

Cenarios 2.1 e 2.5 nas cinco operacoes: a trava, o cancelamento antes da confirmacao, as escritas
simultaneas e a confirmacao que falha depois do cancelamento (D1, D13 e D18). Rodam so quando
ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass

import pytest
from postgres_structure_support import ADMIN, NOW, Structure, run_during
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from org_api.application.errors import (
    DependencyUnavailableError,
    PreconditionFailedError,
    SectorAlreadyExistsError,
    StructureConfirmationError,
    UnknownJobTitlesError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.invitation_canceller import (
    InvitationCancellationError,
)
from org_api.domain.audit import AuditAction
from org_api.domain.job_title import (
    JobTitleAlreadyInactiveError,
    JobTitleData,
)
from org_api.domain.property import PropertyType
from org_api.domain.sector import SectorType

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

@dataclass(frozen=True)
class Operation:
    """Operacao, leitura do que ela muda, linha travada e recusa da segunda simultanea."""

    run: Callable[[Structure], object]
    state: Callable[[Structure], object]
    locked_row: str
    late_error: type[Exception]


OPERATIONS = {
    "inactivateProperty": Operation(
        run=lambda s: s.property_service.inactivate(ADMIN, "p-1", expected_version=1),
        state=lambda s: s.properties.get_by_id("p-1"),
        locked_row="select 1 from properties where id = 'p-1'",
        late_error=PreconditionFailedError,
    ),
    "inactivateSector": Operation(
        run=lambda s: s.sector_service.inactivate(ADMIN, "s-1", expected_version=1),
        state=lambda s: s.sectors.get_by_id("s-1"),
        locked_row="select 1 from sectors where id = 's-1'",
        late_error=PreconditionFailedError,
    ),
    "inactivateJobTitle": Operation(
        run=lambda s: s.job_title_service.inactivate(ADMIN, "c-3"),
        state=lambda s: s.job_titles.get_by_id("c-3"),
        locked_row="select 1 from job_titles where id = 'c-3'",
        late_error=JobTitleAlreadyInactiveError,
    ),
    "replacePropertyTypeSectors": Operation(
        run=lambda s: s.type_service.replace(ADMIN, PropertyType.HOTEL, [], 2),
        state=lambda s: s.type_sectors.get(PropertyType.HOTEL),
        locked_row="select 1 from property_type_sector_versions where property_type = 'hotel'",
        late_error=PreconditionFailedError,
    ),
    "replaceSectorJobTitles": Operation(
        run=lambda s: s.list_service.replace(ADMIN, "s-2", ["c-2"], 2),
        state=lambda s: s.sector_job_titles.get("s-2"),
        locked_row="select 1 from sector_job_title_versions where sector_id = 's-2'",
        late_error=PreconditionFailedError,
    ),
}


@pytest.fixture(params=OPERATIONS, ids=str)
def operation(request: pytest.FixtureRequest) -> Operation:
    return OPERATIONS[request.param]


def test_Cenario21_OCancelamentoRodaComOTravadoEAMudancaAindaForaDoBanco(
    structure: Structure, operation: Operation
) -> None:
    before = operation.state(structure)
    seen: list[object] = []

    def during() -> None:
        with pytest.raises(OperationalError), structure.engine.begin() as connection:
            connection.execute(text(f"{operation.locked_row} for update nowait"))
        seen.append(operation.state(structure))

    structure.canceller.during = during
    operation.run(structure)

    assert seen == [before]
    assert operation.state(structure) != before


def test_Cenario25_SemOCancelamentoATransacaoEDesfeita(
    structure: Structure, operation: Operation
) -> None:
    before = operation.state(structure)
    structure.canceller.error = InvitationCancellationError(status_code=503)

    with pytest.raises(DependencyUnavailableError):
        operation.run(structure)

    assert operation.state(structure) == before
    assert structure.audit.list_events() == []


def test_DuasOperacoesSimultaneasCancelamUmaVezSo(
    structure: Structure, operation: Operation
) -> None:
    second = run_during(
        structure,
        lambda: operation.run(structure),
        lambda: operation.run(structure),
    )

    assert isinstance(second.exception(), operation.late_error)
    assert len(structure.canceller.requests) == 1


def test_D13_AConexaoQueCaiDepoisDoCancelamentoDesfazERegistraAExcecao(
    structure: Structure, operation: Operation
) -> None:
    """A conexao da transacao e encerrada no servidor antes do commit."""

    before = operation.state(structure)

    def during() -> None:
        with structure.engine.begin() as connection:
            ended = connection.scalar(
                text(
                    "select count(pg_terminate_backend(pid)) from pg_stat_activity"
                    " where datname = current_database() and state = 'idle in transaction'"
                )
            )
        assert ended == 1

    structure.canceller.during = during

    with pytest.raises(StructureConfirmationError):
        operation.run(structure)

    assert operation.state(structure) == before
    [event] = structure.audit.list_events()
    assert event.action is AuditAction.INVITATION_CANCELLATION_WITHOUT_STRUCTURE_CHANGE
    assert event.metadata["cancellationOutcome"] == "confirmed"
    assert event.metadata["cancelledInvitationsCount"] == 2
    assert len(structure.failures.failures) == 1


def test_AInativacaoDaPropriedadeEncerraOsResponsaveisNaMesmaTransacao(
    structure: Structure,
) -> None:
    """SPEC-013: `property_managers` so fica vazia com a confirmacao."""

    def count() -> int:
        with structure.engine.connect() as connection:
            return connection.scalar(text("select count(*) from property_managers")) or 0

    seen: list[int] = []
    structure.canceller.during = lambda: seen.append(count())

    OPERATIONS["inactivateProperty"].run(structure)

    assert (seen, count()) == ([1], 0)
    metadata = structure.audit.list_events()[-1].metadata
    assert [item["userId"] for item in metadata["endedResponsibilities"]] == ["user-10"]
    assert metadata["cancelledInvitationsCount"] == 2


def test_ARestricaoDoBancoApareceAntesDoCancelamento(structure: Structure) -> None:
    """O cancelamento nao se desfaz: a violacao precisa aparecer antes dele."""

    current = structure.sectors.get_by_id("s-1")
    assert current is not None
    calls: list[int] = []

    with pytest.raises(SectorAlreadyExistsError):
        structure.sectors.inactivate(
            current.edited("Setor 2", SectorType.OPERATIONAL, NOW),
            NO_HISTORY,
            before_commit=lambda: calls.append(1),
        )

    assert calls == []


@pytest.mark.parametrize("write", ["update", "update_parent"])
def test_D18_AEscritaDeOutroCargoEsperaAInativacao(structure: Structure, write: str) -> None:
    """O `save` e a mudanca de superior tomam a mesma trava da arvore."""

    service = structure.job_title_service
    writes: dict[str, Callable[[], object]] = {
        "update": lambda: service.update(ADMIN, "c-1", JobTitleData("Cargo novo")),
        "update_parent": lambda: service.update_parent(ADMIN, "c-1", "c-2"),
    }

    second = run_during(
        structure, lambda: service.inactivate(ADMIN, "c-3"), writes[write]
    )

    assert second.exception() is None
    assert not structure.job_titles.get_by_id("c-3").is_active  # type: ignore[union-attr]


def test_AEdicaoQueEsperouAInativacaoNaoReativaOCargo(structure: Structure) -> None:
    """Os convites do cargo ja foram cancelados: a edicao troca so o nome e a descricao."""

    service = structure.job_title_service

    second = run_during(
        structure,
        lambda: service.inactivate(ADMIN, "c-3"),
        lambda: service.update(ADMIN, "c-3", JobTitleData("Cargo novo")),
    )

    assert second.exception() is None
    stored = structure.job_titles.get_by_id("c-3")
    assert stored is not None
    assert (stored.name, stored.is_active) == ("Cargo novo", False)


def test_OCargoInativadoNaoEntraNaListaQueEsperavaPorEle(structure: Structure) -> None:
    second = run_during(
        structure,
        lambda: structure.job_title_service.inactivate(ADMIN, "c-3"),
        lambda: structure.list_service.replace(ADMIN, "s-2", ["c-1", "c-2", "c-3"], 2),
    )

    assert isinstance(second.exception(), UnknownJobTitlesError)
    assert structure.sector_job_titles.get("s-2").job_title_ids == ("c-1", "c-2")


def test_AInativacaoDoCargoEsperaASubstituicaoDaListaSemDeadlock(structure: Structure) -> None:
    """A substituicao bloqueia os cargos que ficam; a inativacao ja tem a trava da arvore."""

    second = run_during(
        structure,
        lambda: structure.list_service.replace(ADMIN, "s-2", ["c-2"], 2),
        lambda: structure.job_title_service.inactivate(ADMIN, "c-2"),
    )

    assert second.exception() is None
    assert structure.sector_job_titles.get("s-2").job_title_ids == ("c-2",)
    assert not structure.job_titles.get_by_id("c-2").is_active  # type: ignore[union-attr]
    assert len(structure.canceller.requests) == 2


def test_OSetorInativadoNaoEVinculadoAoTipoQueEsperavaPorEle(structure: Structure) -> None:
    second = run_during(
        structure,
        lambda: structure.sector_service.inactivate(ADMIN, "s-1", expected_version=1),
        lambda: structure.type_service.replace(ADMIN, PropertyType.HOTEL, ["s-2", "s-1"], 2),
    )

    assert second.exception() is not None
    assert structure.type_sectors.get(PropertyType.HOTEL).sector_ids == ("s-2",)
