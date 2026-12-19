"""Repositorio PostgreSQL dos cargos vinculados a cada setor (TASK-ORG-010)."""

from __future__ import annotations

from collections.abc import Callable, Iterable

from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import PreconditionFailedError, UnknownJobTitlesError
from org_api.application.ports.history_repository import HistoryWriter
from org_api.domain.history import HistoryReference
from org_api.domain.job_title import JobTitleStatus
from org_api.domain.sector import SectorAlreadyInactiveError, SectorStatus, SectorType
from org_api.domain.sector_job_titles import SectorJobTitles
from org_api.infrastructure.database.models import (
    JobTitleModel,
    SectorJobTitleModel,
    SectorJobTitleVersionModel,
    SectorModel,
)
from org_api.infrastructure.repositories.postgres_history_repository import (
    PostgresHistoryRepository,
)

# Espaco das travas consultivas de `lock_sector_lists_of`; a forma de duas chaves nao colide
# com a de uma, usada pela arvore de cargos.
_SECTOR_LISTS_LOCK_SPACE = 57_002


class PostgresSectorJobTitleRepository:
    """Persistencia SQLAlchemy sincrona; a substituicao e uma unica transacao."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, sector_id: str) -> SectorJobTitles:
        with self._session_factory() as session:
            return _read(session, sector_id)

    def replace(
        self,
        sector_id: str,
        job_title_ids: tuple[str, ...],
        expected_version: int,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> SectorJobTitles:
        try:
            with self._session_factory.begin() as session:
                _lock_active_sector(session, sector_id)

                # A linha da versao fica bloqueada ate o fim da transacao: duas substituicoes
                # a partir da mesma versao nao passam juntas pela comparacao (ADR-017).
                version_row = session.get(
                    SectorJobTitleVersionModel, sector_id, with_for_update=True
                )
                if version_row is None:
                    version_row = SectorJobTitleVersionModel(sector_id=sector_id, version=1)
                    session.add(version_row)

                if version_row.version != expected_version:
                    raise PreconditionFailedError

                previous_ids = _read(session, sector_id).job_title_ids
                lock_sector_lists_of(session, {*previous_ids} ^ {*job_title_ids})
                lock_job_titles(session, previous_ids, job_title_ids)
                links = links_before(session, sector_id, previous_ids, job_title_ids)

                session.execute(
                    delete(SectorJobTitleModel).where(SectorJobTitleModel.sector_id == sector_id)
                )
                session.add_all(
                    SectorJobTitleModel(
                        sector_id=sector_id,
                        job_title_id=job_title_id,
                        position=position,
                    )
                    for position, job_title_id in enumerate(job_title_ids)
                )
                version_row.version = expected_version + 1
                PostgresHistoryRepository.append(session, history(*links))
                if before_commit is not None:
                    # As restricoes do banco aparecem no `flush`, antes do cancelamento dos
                    # convites, que nao se desfaz (SPEC-010, D1).
                    session.flush()
                    before_commit()
        except IntegrityError as exc:
            # Duas primeiras substituicoes simultaneas de um setor sem linha de versao
            # violam a chave primaria da versao. Qualquer outra violacao segue como erro.
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            if constraint != "sector_job_title_versions_pkey":
                raise
            raise PreconditionFailedError from exc

        return SectorJobTitles(
            sector_id=sector_id,
            job_title_ids=job_title_ids,
            version=expected_version + 1,
        )

    def sectors_listing(self, job_title_id: str) -> tuple[str, ...]:
        with self._session_factory() as session:
            return tuple(
                session.scalars(
                    select(SectorJobTitleModel.sector_id)
                    .where(SectorJobTitleModel.job_title_id == job_title_id)
                    .order_by(SectorJobTitleModel.sector_id)
                )
            )

    def job_titles_of_sector_type(self, sector_type: SectorType) -> frozenset[str]:
        """Cargos das listas dos setores ativos do tipo, em uma consulta (TASK-ORG-017)."""

        with self._session_factory() as session:
            return frozenset(
                session.scalars(
                    select(SectorJobTitleModel.job_title_id)
                    .join(SectorModel, SectorModel.id == SectorJobTitleModel.sector_id)
                    .where(
                        SectorModel.type == sector_type.value,
                        SectorModel.status == SectorStatus.ACTIVE.value,
                    )
                    .distinct()
                )
            )


def _lock_active_sector(session: Session, sector_id: str) -> None:
    """Bloqueia o setor para leitura ate o fim da transacao e exige que esteja ativo.

    O servico ja conferiu o setor antes, fora desta transacao. Conferir de novo com o
    bloqueio impede que uma inativacao simultanea, que bloqueia a linha do setor para
    escrita, deixe um setor inativo receber cargos.
    """

    status = session.scalar(
        select(SectorModel.status).where(SectorModel.id == sector_id).with_for_update(read=True)
    )
    if status != SectorStatus.ACTIVE.value:
        raise SectorAlreadyInactiveError


def lock_sector_lists_of(session: Session, job_title_ids: Iterable[str]) -> None:
    """Serializa quem muda em que setores cada cargo esta: a substituicao da lista de um setor
    e a inativacao do setor, que grava os setores anteriores do cargo no historico (SPEC-012,
    D3; SPEC-010, FR-025).

    E uma trava consultiva, e nao a da linha do cargo: a inativacao do cargo segura a linha
    durante a chamada ao Servico de Usuarios, e a do setor nao deve esperar por ela. A ordem
    do identificador evita a espera em ciclo. O SQLite dos testes ja serializa as escritas.
    """

    if session.get_bind().dialect.name != "postgresql":
        return

    for job_title_id in sorted(job_title_ids):
        session.execute(
            text("SELECT pg_advisory_xact_lock(:space, hashtext(:job_title_id))"),
            {"space": _SECTOR_LISTS_LOCK_SPACE, "job_title_id": job_title_id},
        )


def lock_job_titles(
    session: Session, previous_ids: tuple[str, ...], job_title_ids: tuple[str, ...]
) -> None:
    """Bloqueia os cargos, exige que os da lista nova existam e que os que entram estejam ativos.

    So o cargo que entra na lista agora precisa estar ativo (`RN-ORG-98`); o que ja
    estava nela pode continuar mesmo inativo (`RN-ORG-99`).

    Os retirados tambem sao bloqueados, e o bloqueio (`FOR NO KEY UPDATE`) exclui o de outro
    setor: duas substituicoes simultaneas com o mesmo cargo gravariam no historico dele a
    lista anterior de setores errada (SPEC-012, D3). O bloqueio segue a ordem do
    identificador, como em `_lock_with_children` do repositorio de cargos, que bloqueia
    varios cargos na mesma transacao: em ordens diferentes, as duas se esperariam em ciclo
    (SPEC-010, D7).
    """

    if not job_title_ids and not previous_ids:
        return

    rows = session.execute(
        select(JobTitleModel.id, JobTitleModel.status)
        .where(JobTitleModel.id.in_({*job_title_ids, *previous_ids}))
        .order_by(JobTitleModel.id)
        .with_for_update(key_share=True)
    )
    status_by_id = {job_title_id: status for job_title_id, status in rows}
    kept = set(previous_ids)
    for job_title_id in job_title_ids:
        status = status_by_id.get(job_title_id)
        if status is None:
            raise UnknownJobTitlesError
        if status != JobTitleStatus.ACTIVE.value and job_title_id not in kept:
            raise UnknownJobTitlesError


def links_before(
    session: Session,
    sector_id: str,
    previous_ids: tuple[str, ...],
    job_title_ids: tuple[str, ...],
) -> tuple[
    HistoryReference,
    tuple[HistoryReference, ...],
    tuple[HistoryReference, ...],
    dict[str, list[HistoryReference]],
]:
    """O que o historico precisa, lido com as linhas bloqueadas e antes da gravacao (D6): o
    setor, os cargos anteriores e os novos, com o nome, e os setores anteriores de cada cargo
    que entra ou sai."""

    sector_name = session.scalar(select(SectorModel.name).where(SectorModel.id == sector_id))
    job_title_rows = session.execute(
        select(JobTitleModel.id, JobTitleModel.name).where(
            JobTitleModel.id.in_({*previous_ids, *job_title_ids})
        )
    )
    names = {job_title_id: name for job_title_id, name in job_title_rows}
    previous_sectors: dict[str, list[HistoryReference]] = {}
    for job_title_id, listed_sector_id, listed_sector_name in session.execute(
        select(SectorJobTitleModel.job_title_id, SectorModel.id, SectorModel.name)
        .join(SectorModel, SectorModel.id == SectorJobTitleModel.sector_id)
        .where(SectorJobTitleModel.job_title_id.in_({*previous_ids} ^ {*job_title_ids}))
        .order_by(SectorModel.normalized_name, SectorModel.id)
    ):
        previous_sectors.setdefault(job_title_id, []).append(
            HistoryReference(listed_sector_id, listed_sector_name)
        )

    return (
        HistoryReference(sector_id, sector_name),
        tuple(HistoryReference(item, names.get(item)) for item in previous_ids),
        tuple(HistoryReference(item, names.get(item)) for item in job_title_ids),
        previous_sectors,
    )


def _read(session: Session, sector_id: str) -> SectorJobTitles:
    version_row = session.get(SectorJobTitleVersionModel, sector_id)
    job_title_ids = tuple(
        session.scalars(
            select(SectorJobTitleModel.job_title_id)
            .where(SectorJobTitleModel.sector_id == sector_id)
            .order_by(SectorJobTitleModel.position)
        )
    )

    return SectorJobTitles(
        sector_id=sector_id,
        job_title_ids=job_title_ids,
        version=version_row.version if version_row is not None else 1,
    )
