"""Repositorio PostgreSQL do catalogo de cargos."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import delete, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import (
    InvalidJobTitleParentError,
    JobTitleAlreadyExistsError,
    JobTitleHierarchyCycleError,
    JobTitleInUseError,
    JobTitleNotFoundError,
)
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.job_title_repository import (
    JobTitlePage,
    JobTitleQuery,
    JobTitleRemoval,
    JobTitleSortBy,
)
from org_api.domain.history import HistoryReference
from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus
from org_api.infrastructure.database.models import JobTitleModel, SectorJobTitleModel
from org_api.infrastructure.repositories.integrity_errors import violates
from org_api.infrastructure.repositories.postgres_history_repository import (
    PostgresHistoryRepository,
)


class PostgresJobTitleRepository:
    """Persistencia SQLAlchemy sincrona dos cargos."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, job_title: JobTitle, history: HistoryWriter) -> None:
        """Grava o cargo sob a trava da arvore, que a inativacao tambem toma (SPEC-010, D18)."""

        previous = None
        try:
            with self._session_factory.begin() as session:
                _lock_job_title_tree(session)
                # A linha fica travada para o valor anterior do historico ser o da gravacao
                # que veio antes (SPEC-012, D3): o cargo nao tem versao.
                model = session.get(JobTitleModel, job_title.job_title_id, with_for_update=True)
                if model is None:
                    session.add(JobTitleModel.create(job_title))
                else:
                    previous = model.to_domain()
                    model.update_from_domain(job_title)
                PostgresHistoryRepository.append(session, history(previous, job_title))
        except IntegrityError as exc:
            # A restricao de nome normalizado unico cobre o cadastro simultaneo do mesmo nome.
            # Outra violacao, como a do historico, segue como erro.
            if not violates(exc, _NAME_UNIQUE, "job_titles.name_key"):
                raise
            raise JobTitleAlreadyExistsError from exc

    def get_by_id(self, job_title_id: str) -> JobTitle | None:
        with self._session_factory() as session:
            model = session.get(JobTitleModel, job_title_id)
            return model.to_domain() if model is not None else None

    def get_by_ids(self, job_title_ids: tuple[str, ...]) -> dict[str, JobTitle]:
        if not job_title_ids:
            return {}

        with self._session_factory() as session:
            models = session.scalars(
                select(JobTitleModel).where(JobTitleModel.id.in_(job_title_ids))
            )
            return {model.id: model.to_domain() for model in models}

    def get_by_name_key(self, name_key: str) -> JobTitle | None:
        with self._session_factory() as session:
            model = session.scalars(
                select(JobTitleModel).where(JobTitleModel.name_key == name_key)
            ).first()
            return model.to_domain() if model is not None else None

    def list_page(self, query: JobTitleQuery) -> JobTitlePage:
        conditions = []
        if query.statuses:
            conditions.append(
                JobTitleModel.status.in_(sorted(status.value for status in query.statuses))
            )
        if query.search:
            # Escapa % e _ para que a busca trate o texto digitado como texto, nao como padrao.
            escaped = (
                query.search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            )
            conditions.append(JobTitleModel.name.ilike(f"%{escaped}%", escape="\\"))
        if query.job_title_ids is not None:
            conditions.append(JobTitleModel.id.in_(sorted(query.job_title_ids)))

        with self._session_factory() as session:
            total_items = (
                session.scalar(select(func.count()).select_from(JobTitleModel).where(*conditions))
                or 0
            )
            models = session.scalars(
                select(JobTitleModel)
                .where(*conditions)
                .order_by(*_order_by(query))
                .offset(query.offset)
                .limit(query.limit)
            ).all()

            return JobTitlePage(
                items=tuple(model.to_domain() for model in models),
                total_items=total_items,
            )

    def descendant_ids(self, job_title_id: str) -> frozenset[str]:
        with self._session_factory() as session:
            return _descendant_ids(session, job_title_id)

    def child_ids(self, job_title_id: str) -> frozenset[str]:
        with self._session_factory() as session:
            return frozenset(
                session.scalars(
                    select(JobTitleModel.id).where(
                        JobTitleModel.parent_job_title_id == job_title_id
                    )
                )
            )

    def update_parent(
        self,
        job_title_id: str,
        parent_job_title_id: str | None,
        updated_at: datetime,
        history: HistoryWriter,
    ) -> JobTitle:
        """Confere o superior e grava na mesma transacao, sob uma trava da arvore.

        Sem a trava, "A abaixo de B" e "B abaixo de A", gravados ao mesmo tempo, passariam
        os dois pela conferencia e formariam um ciclo, ou terminariam em deadlock entre a
        trava da linha e a da chave estrangeira. A situacao do superior tambem e conferida
        aqui: ele pode ter sido inativado ou excluido durante a espera (SPEC-010, D7).
        """

        with self._session_factory.begin() as session:
            _lock_job_title_tree(session)
            model = session.get(JobTitleModel, job_title_id, with_for_update=True)
            if model is None:
                raise JobTitleNotFoundError
            if parent_job_title_id is not None:
                parent = session.get(JobTitleModel, parent_job_title_id)
                if parent is None or parent.status != JobTitleStatus.ACTIVE.value:
                    raise InvalidJobTitleParentError
                if parent_job_title_id in _descendant_ids(session, job_title_id):
                    raise JobTitleHierarchyCycleError

            previous_parent_id = model.parent_job_title_id
            model.parent_job_title_id = parent_job_title_id
            model.updated_at = updated_at
            session.flush()
            PostgresHistoryRepository.append(
                session,
                history(
                    job_title_id,
                    _reference(session, previous_parent_id),
                    _reference(session, parent_job_title_id),
                ),
            )
            return model.to_domain()

    def update_data(
        self,
        job_title_id: str,
        data: JobTitleData,
        updated_at: datetime,
        history: HistoryWriter,
    ) -> JobTitle:
        try:
            with self._session_factory.begin() as session:
                _lock_job_title_tree(session)
                model = session.get(JobTitleModel, job_title_id, with_for_update=True)
                if model is None:
                    raise JobTitleNotFoundError

                previous = model.to_domain()
                updated = previous.with_data(data, updated_at=updated_at)
                model.update_from_domain(updated)
                PostgresHistoryRepository.append(session, history(previous, updated))
        except IntegrityError as exc:
            # O nome normalizado e unico, como em `save`.
            if not violates(exc, _NAME_UNIQUE, "job_titles.name_key"):
                raise
            raise JobTitleAlreadyExistsError from exc

        return updated

    def activate(
        self, job_title_id: str, updated_at: datetime, history: HistoryWriter
    ) -> JobTitle:
        with self._session_factory.begin() as session:
            _lock_job_title_tree(session)
            model = session.get(JobTitleModel, job_title_id, with_for_update=True)
            if model is None:
                raise JobTitleNotFoundError

            previous = model.to_domain()
            active = previous.activate(updated_at=updated_at)
            model.update_from_domain(active)
            PostgresHistoryRepository.append(session, history(previous, active))

        return active

    def inactivate(
        self,
        job_title_id: str,
        updated_at: datetime,
        history: HistoryWriter,
        before_commit: Callable[[], None],
    ) -> JobTitleRemoval:
        """Trava a arvore, depois os cargos, e confirma so depois do `before_commit`.

        A substituicao da lista de um setor bloqueia cargos para leitura, nunca pede a trava
        da arvore e segue a mesma ordem de `_lock_with_children`, entao as duas nao se
        esperam em ciclo.
        """

        with self._session_factory.begin() as session:
            _lock_job_title_tree(session)
            model, children = _lock_with_children(session, job_title_id)

            previous = model.to_domain()
            inactive = previous.inactivate(updated_at=updated_at)
            model.update_from_domain(inactive)
            removal = _relink_children(inactive, children, updated_at)
            PostgresHistoryRepository.append(
                session, history(previous, inactive, *_relink_history(session, removal))
            )
            session.flush()
            before_commit()

        return removal

    def delete(
        self, job_title_id: str, updated_at: datetime, history: HistoryWriter
    ) -> JobTitleRemoval:
        """Religa os cargos de baixo e apaga o cargo, com as travas de `inactivate`.

        Os cargos sao religados antes: a chave estrangeira `ON DELETE SET NULL` mandaria
        todos ao topo (SPEC-010, D7).

        O servico confere o uso antes, fora desta transacao. Se outra requisicao colocar o
        cargo na lista de um setor nesse intervalo, a chave estrangeira de
        `sector_job_titles` recusa a exclusao, e a resposta e a mesma do cargo em uso
        (HTTP 409 `JOB_TITLE_IN_USE`), em vez de um erro inesperado (TASK-ORG-010). A
        violacao de qualquer outra restricao segue como erro, para nao esconder a causa.
        """

        try:
            with self._session_factory.begin() as session:
                _lock_job_title_tree(session)
                model, children = _lock_with_children(session, job_title_id)

                removal = _relink_children(model.to_domain(), children, updated_at)
                PostgresHistoryRepository.append(
                    session, history(*_relink_history(session, removal))
                )
                session.flush()
                session.execute(delete(JobTitleModel).where(JobTitleModel.id == job_title_id))
        except IntegrityError as exc:
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            if constraint != _SECTOR_LIST_FK:
                raise

            with self._session_factory() as session:
                sectors_count = session.scalar(
                    select(func.count())
                    .select_from(SectorJobTitleModel)
                    .where(SectorJobTitleModel.job_title_id == job_title_id)
                )
            raise JobTitleInUseError(
                {"sectorsCount": sectors_count or 0, "linkedUsersCount": 0}
            ) from exc

        return removal


# Restricao do nome unico, criada sem nome pela migration 20261014_org004a: o nome e o padrao
# do PostgreSQL.
_NAME_UNIQUE = "job_titles_name_key_key"

# Chave estrangeira de `sector_job_titles` para `job_titles` (migration 20261020_org010a).
_SECTOR_LIST_FK = "fk_sector_job_titles_job_title_id_job_titles"

# Chave da trava de transacao que serializa as mudancas da arvore de cargos; o numero so
# precisa ser unico entre as travas do banco de Estrutura Organizacional.
_JOB_TITLE_TREE_LOCK_KEY = 57_001


def _lock_job_title_tree(session: Session) -> None:
    """Toma a trava de transacao da arvore; o PostgreSQL a solta no commit ou no rollback.

    O SQLite dos testes unitarios nao tem essa funcao e ja serializa as escritas.
    """

    if session.get_bind().dialect.name == "postgresql":
        session.execute(
            text("SELECT pg_advisory_xact_lock(:key)"),
            {"key": _JOB_TITLE_TREE_LOCK_KEY},
        )


def _lock_with_children(
    session: Session, job_title_id: str
) -> tuple[JobTitleModel, list[JobTitleModel]]:
    """Bloqueia o cargo e os diretamente abaixo, todos na ordem do identificador.

    E a ordem de `_lock_job_titles`, da substituicao da lista de um setor. Exige a trava da
    arvore, que impede outro cargo de entrar abaixo deste no intervalo.
    """

    models = session.scalars(
        select(JobTitleModel)
        .where(
            or_(
                JobTitleModel.id == job_title_id,
                JobTitleModel.parent_job_title_id == job_title_id,
            )
        )
        .order_by(JobTitleModel.id)
        .with_for_update()
    ).all()
    removed = next((model for model in models if model.id == job_title_id), None)
    if removed is None:
        raise JobTitleNotFoundError

    return removed, [model for model in models if model is not removed]


def _relink_children(
    removed: JobTitle, children: list[JobTitleModel], updated_at: datetime
) -> JobTitleRemoval:
    """Passa os cargos diretamente abaixo ao superior do removido, ou ao topo (D7)."""

    for child in children:
        child.parent_job_title_id = removed.parent_job_title_id
        child.updated_at = updated_at

    return JobTitleRemoval(removed, tuple(child.id for child in children))


def _relink_history(
    session: Session, removal: JobTitleRemoval
) -> tuple[tuple[str, ...], HistoryReference, HistoryReference | None]:
    """Os cargos religados, o removido e o superior que os recebeu, para o historico."""

    removed = removal.job_title

    return (
        removal.relinked_job_title_ids,
        HistoryReference(removed.job_title_id, removed.name),
        _reference(session, removed.parent_job_title_id),
    )


def _reference(session: Session, job_title_id: str | None) -> HistoryReference | None:
    """Cargo superior com o nome do momento, para o historico; None e o topo da arvore."""

    if job_title_id is None:
        return None

    return HistoryReference(
        job_title_id,
        session.scalar(select(JobTitleModel.name).where(JobTitleModel.id == job_title_id)),
    )


def _descendant_ids(session: Session, job_title_id: str) -> frozenset[str]:
    """Cargos abaixo do informado, por consulta recursiva.

    O `UNION`, e nao o `UNION ALL`, descarta as linhas repetidas e faz a consulta parar
    mesmo diante de um ciclo gravado fora do servico.
    """

    tree = (
        select(JobTitleModel.id)
        .where(JobTitleModel.parent_job_title_id == job_title_id)
        .cte("descendants", recursive=True)
    )
    tree = tree.union(
        select(JobTitleModel.id).join(tree, JobTitleModel.parent_job_title_id == tree.c.id)
    )
    found = set(session.scalars(select(tree.c.id)))
    found.discard(job_title_id)

    return frozenset(found)


def _order_by(query: JobTitleQuery):
    if query.sort_by is JobTitleSortBy.CREATED_AT:
        column = JobTitleModel.created_at
    else:
        column = func.lower(JobTitleModel.name)

    primary = column.desc() if query.descending else column.asc()
    tie_breaker = JobTitleModel.id.desc() if query.descending else JobTitleModel.id.asc()

    return (primary, tie_breaker)
