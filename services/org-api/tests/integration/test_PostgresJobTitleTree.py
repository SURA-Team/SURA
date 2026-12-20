"""Arvore de cargos contra um PostgreSQL de verdade (TASK-ORG-057, ADR-030; SPEC-010, T051).

Confere a consulta recursiva, a trava que impede duas definicoes simultaneas de formar
um ciclo e a heranca do cargo superior com as operacoes simultaneas. Roda so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel,
por exemplo:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier

import pytest
from alembic import command
from alembic.config import Config
from postgres_structure_support import (
    ADMIN,
    WAIT_SECONDS,
    Structure,
    run_during,
    wait_for_blocked,
)
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from org_api.application.errors import (
    DependencyUnavailableError,
    InvalidJobTitleParentError,
    JobTitleHierarchyCycleError,
    JobTitleInUseError,
    JobTitleNotFoundError,
    UnknownJobTitlesError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.invitation_canceller import InvitationCancellationError
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresJobTitleRepository

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 10, 29, 12, 0, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def repositorio(monkeypatch: pytest.MonkeyPatch) -> Iterator[PostgresJobTitleRepository]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield PostgresJobTitleRepository(create_session_factory(engine))
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _save(repository: PostgresJobTitleRepository, number: int) -> str:
    job_title = JobTitle.new(
        job_title_id=f"job-title-{number}",
        code=f"CAR-{number:04d}",
        data=JobTitleData(name=f"Cargo {number}"),
        created_at=NOW,
    )
    repository.save(job_title, NO_HISTORY)
    return job_title.job_title_id


def test_ConsultaRecursivaDevolveTodosOsNiveis(repositorio) -> None:
    a, b, c, d = (_save(repositorio, number) for number in range(1, 5))
    repositorio.update_parent(b, a, updated_at=NOW, history=NO_HISTORY)
    repositorio.update_parent(c, b, updated_at=NOW, history=NO_HISTORY)
    repositorio.update_parent(d, c, updated_at=NOW, history=NO_HISTORY)

    assert repositorio.descendant_ids(a) == {b, c, d}
    assert repositorio.descendant_ids(c) == {d}
    # SPEC-010, D7: so os diretamente abaixo.
    assert repositorio.child_ids(a) == {b}


def test_CicloERecusadoSemGravar(repositorio) -> None:
    a, b, c = (_save(repositorio, number) for number in range(1, 4))
    repositorio.update_parent(b, a, updated_at=NOW, history=NO_HISTORY)
    repositorio.update_parent(c, b, updated_at=NOW, history=NO_HISTORY)

    with pytest.raises(JobTitleHierarchyCycleError):
        repositorio.update_parent(a, c, updated_at=NOW, history=NO_HISTORY)

    assert repositorio.get_by_id(a).parent_job_title_id is None


def test_DefinicoesSimultaneasOpostasNuncaFormamCiclo(repositorio) -> None:
    # "A abaixo de B" e "B abaixo de A" ao mesmo tempo: so uma pode vencer.
    for round_number in range(20):
        a = _save(repositorio, 100 + 2 * round_number)
        b = _save(repositorio, 101 + 2 * round_number)
        barrier = Barrier(2)

        def place(pair: tuple[str, str], barrier: Barrier = barrier) -> str:
            child, parent = pair
            barrier.wait()
            try:
                repositorio.update_parent(child, parent, updated_at=NOW, history=NO_HISTORY)
            except JobTitleHierarchyCycleError:
                return "ciclo"
            return "gravado"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(pool.map(place, [(a, b), (b, a)]))

        assert results == ["ciclo", "gravado"]
        parents = {
            repositorio.get_by_id(a).parent_job_title_id,
            repositorio.get_by_id(b).parent_job_title_id,
        }
        assert None in parents


# SPEC-010, D7: heranca do cargo superior na inativacao e na exclusao, com as travas.


@pytest.fixture
def tree(structure: Structure) -> Structure:
    """`c-9` abaixo de `c-3`, com `c-1` e `c-5` logo abaixo dele; a lista de `s-2` fica vazia."""

    for number in (5, 9):
        structure.job_titles.save(
            JobTitle.new(f"c-{number}", f"CAR-000{number}", JobTitleData(f"Cargo {number}"), NOW),
            NO_HISTORY,
        )
    for child, parent in (("c-9", "c-3"), ("c-1", "c-9"), ("c-5", "c-9")):
        structure.job_titles.update_parent(child, parent, updated_at=NOW, history=NO_HISTORY)
    structure.sector_job_titles.replace("s-2", (), expected_version=2, history=NO_HISTORY)

    return structure


def _inactivate(tree: Structure, job_title_id: str) -> Callable[[], object]:
    return lambda: tree.job_title_service.inactivate(ADMIN, job_title_id)


def _delete(tree: Structure, job_title_id: str) -> Callable[[], object]:
    return lambda: tree.job_title_service.delete(ADMIN, job_title_id)


def _replace_list(tree: Structure, *job_title_ids: str) -> Callable[[], object]:
    return lambda: tree.list_service.replace(ADMIN, "s-2", list(job_title_ids), 3)


def _parent(tree: Structure, job_title_id: str) -> str | None:
    job_title = tree.job_titles.get_by_id(job_title_id)
    assert job_title is not None

    return job_title.parent_job_title_id


def _run_behind_lock(
    tree: Structure, locked_id: str, first: Callable[[], object], second: Callable[[], object]
) -> list[BaseException | None]:
    """Para `first` na linha de `locked_id`, poe `second` atras dela e entao solta a linha."""

    with ThreadPoolExecutor(max_workers=2) as pool:
        with tree.engine.begin() as connection:
            connection.execute(
                text("select 1 from job_titles where id = :id for update"), {"id": locked_id}
            )
            started = [pool.submit(first)]
            wait_for_blocked(tree.engine, started[0])
            started.append(pool.submit(second))
            wait_for_blocked(tree.engine, started[1], count=2)

        return [future.exception(timeout=WAIT_SECONDS) for future in started]


@pytest.mark.parametrize("remove", [_inactivate, _delete], ids=["inativar", "excluir"])
def test_Cenarios32E33_OsCargosDeBaixoHerdamOSuperior(
    tree: Structure, remove: Callable[[Structure, str], Callable[[], object]]
) -> None:
    remove(tree, "c-9")()

    assert (_parent(tree, "c-1"), _parent(tree, "c-5")) == ("c-3", "c-3")

    remove(tree, "c-3")()

    assert (_parent(tree, "c-1"), _parent(tree, "c-5")) == (None, None)


def test_SemOCancelamentoAArvoreVoltaJuntoComOCargo(tree: Structure) -> None:
    seen: list[str | None] = []
    tree.canceller.during = lambda: seen.append(_parent(tree, "c-1"))
    tree.canceller.error = InvitationCancellationError(status_code=503)

    with pytest.raises(DependencyUnavailableError):
        _inactivate(tree, "c-9")()

    tree.canceller.error = None
    assert _parent(tree, "c-1") == "c-9"

    _inactivate(tree, "c-9")()

    # Durante o cancelamento, a heranca ainda nao foi confirmada.
    assert seen == ["c-9"]
    assert _parent(tree, "c-1") == "c-3"


def test_AExclusaoRecusadaPelaListaDeUmSetorMantemAArvore(tree: Structure) -> None:
    _replace_list(tree, "c-9")()

    with pytest.raises(JobTitleInUseError):
        _delete(tree, "c-9")()

    assert (_parent(tree, "c-1"), _parent(tree, "c-5")) == ("c-9", "c-9")


@pytest.mark.parametrize("remove", [_inactivate, _delete], ids=["inativar", "excluir"])
@pytest.mark.parametrize("list_first", [True, False], ids=["lista-antes", "cargo-antes"])
def test_RemoverOCargoESubstituirAListaNaoTerminamEmDeadlock(
    tree: Structure,
    remove: Callable[[Structure, str], Callable[[], object]],
    list_first: bool,
) -> None:
    """As duas bloqueiam `c-1`, `c-5` e `c-9`; parada em `c-5`, a primeira ja tem `c-1`.

    Se a remocao bloqueasse `c-9` antes dos cargos de baixo, cada uma esperaria pela outra.
    """

    removal = remove(tree, "c-9")
    replacement = _replace_list(tree, "c-9", "c-5", "c-1")
    order = (replacement, removal) if list_first else (removal, replacement)

    errors = _run_behind_lock(tree, "c-5", *order)

    assert not any(isinstance(error, OperationalError) for error in errors)
    if list_first:
        # A lista entrou antes: so a exclusao e recusada, pelo uso.
        assert errors[0] is None
        expected = JobTitleInUseError if remove is _delete else type(None)
        assert isinstance(errors[1], expected)
    else:
        # O cargo saiu antes: a lista nao pode mais recebe-lo.
        assert errors[0] is None
        assert isinstance(errors[1], UnknownJobTitlesError)


def test_ExcluirEInativarSimultaneosReligamEmSequencia(tree: Structure) -> None:
    """A exclusao de `c-9` espera a inativacao do superior dele e le a arvore nova."""

    second = run_during(tree, _inactivate(tree, "c-3"), _delete(tree, "c-9"))

    assert second.exception() is None
    assert tree.job_titles.get_by_id("c-9") is None
    assert (_parent(tree, "c-1"), _parent(tree, "c-5")) == (None, None)


def test_InativarEsperaAExclusaoDoCargoDeBaixo(tree: Structure) -> None:
    errors = _run_behind_lock(tree, "c-5", _delete(tree, "c-9"), _inactivate(tree, "c-3"))

    assert errors == [None, None]
    assert (_parent(tree, "c-1"), _parent(tree, "c-5")) == (None, None)


def test_InativarOMesmoCargoQueAExclusaoRemoveuResponde404(tree: Structure) -> None:
    errors = _run_behind_lock(tree, "c-5", _delete(tree, "c-9"), _inactivate(tree, "c-9"))

    assert errors[0] is None
    assert isinstance(errors[1], JobTitleNotFoundError)
    assert tree.canceller.requests == []


def test_OCargoNaoEntraAbaixoDoQueFoiInativadoDuranteAEspera(tree: Structure) -> None:
    second = run_during(
        tree,
        _inactivate(tree, "c-9"),
        lambda: tree.job_title_service.update_parent(ADMIN, "c-2", "c-9"),
    )

    assert isinstance(second.exception(), InvalidJobTitleParentError)
    assert _parent(tree, "c-2") is None


def test_AReativacaoQueEsperavaMantemOSuperiorHerdado(tree: Structure) -> None:
    _inactivate(tree, "c-1")()

    second = run_during(
        tree,
        _inactivate(tree, "c-9"),
        lambda: tree.job_title_service.activate(ADMIN, "c-1"),
    )

    assert second.exception() is None
    assert tree.job_titles.get_by_id("c-1").is_active  # type: ignore[union-attr]
    assert _parent(tree, "c-1") == "c-3"
