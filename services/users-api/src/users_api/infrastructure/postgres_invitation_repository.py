"""Repositorio PostgreSQL do convite de funcionario (TASK-USER-005)."""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime, timedelta
from itertools import batched
from typing import Any

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    EmailAlreadyInUseError,
    EmailBelongsToInactiveUserError,
    InvitationAlreadyPendingError,
    InvitationChangedDuringCancellationError,
    JobTitleWithoutRolesError,
    OperationKeyConflictError,
    PermissionDeniedError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.domain.invitation import (
    EMAIL_IN_USE_STATUSES,
    PENDING_INVITATION_STATUSES,
    BatchCancellation,
    BatchCancellationResult,
    ExpiredInvitation,
    InvitationEventType,
    InvitationPage,
    InvitationRecord,
    InvitationRequest,
    Inviter,
    PreparedInvitation,
    StartedBatchCancellation,
    StartedCancellation,
)
from users_api.domain.invitation_target import InvitationTarget
from users_api.domain.permissions import INVITATIONS_CREATE
from users_api.domain.scope import Reach
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.database import (
    InvitationCancellationModel,
    InvitationEventModel,
    InvitationSendModel,
    JobTitleRoleModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
)
from users_api.infrastructure.postgres_user_link_repository import target_condition
from users_api.infrastructure.scope_conditions import reach_condition

# Validade da senha temporaria, fixa e definida pela Auth API (RN-AUTH-39).
TEMPORARY_PASSWORD_VALIDITY = timedelta(hours=24)

# O PostgreSQL aceita ate 65.535 parametros por consulta, e 100 alvos de 1.000 propriedades
# passam disso: alvos e identificadores vao em blocos.
TARGETS_PER_QUERY = 30
IDS_PER_QUERY = 1000


class PostgresInvitationRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def check(self, request: InvitationRequest, inviter_id: str | None) -> None:
        # Sem a conferencia dos perfis do cargo: ela vem no `prepare`, depois da Estrutura,
        # para um cargo inexistente receber 400 e nao 409 (TASK-INFRA-019).
        with self._session_factory() as session:
            _classify(session, request, inviter_id, check_roles=False)

    def prepare(
        self, request: InvitationRequest, inviter_id: str | None, now: datetime
    ) -> PreparedInvitation:
        with self._session_factory.begin() as session:
            # Serializa convites para o mesmo e-mail: dois pedidos simultaneos nao criam
            # dois convidados nem dois envios pendentes. So no PostgreSQL.
            if session.get_bind().dialect.name == "postgresql":
                session.execute(
                    select(func.pg_advisory_xact_lock(func.hashtext(f"invitation:{request.email}")))
                )

            user, pending = _classify(session, request, inviter_id)
            pending = _discard_if_stale(session, pending, now)
            resumed = pending is not None

            if user is None:
                user = UserModel(
                    id=str(uuid.uuid4()),
                    email=request.email,
                    status=UserStatus.INVITED.value,
                    created_at=now,
                )
                session.add(user)
            else:
                # Convite cancelado volta a `invited`; o envio pendente e retomado.
                user.status = UserStatus.INVITED.value
                if pending is None:
                    # Novo convite: as datas do convite cancelado nao valem mais.
                    user.invitation_sent_at = None
                    user.invitation_expires_at = None

            user.admission_date = request.admission_date
            user.invited_by = inviter_id
            session.flush()

            _replace_link(session, user.id, request)
            _copy_job_title_roles(session, user.id, request.job_title_id)

            if pending is None:
                pending = InvitationSendModel(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    requested_by=inviter_id,
                    requested_at=now,
                )
                session.add(pending)

            return PreparedInvitation(
                user_id=user.id,
                email=user.email,
                send_id=pending.id,
                created_at=user.created_at or now,
                resumed=resumed,
            )

    def complete(
        self, send_id: str, sent_at: datetime, expires_at: datetime, event: InvitationEventType
    ) -> None:
        with self._session_factory.begin() as session:
            send = session.get(InvitationSendModel, send_id, with_for_update=True)
            # Ja concluido por uma repeticao simultanea: nada muda, sem evento repetido.
            if send is None or send.completed_at is not None:
                return

            send.completed_at = sent_at
            send.expires_at = expires_at
            session.execute(
                update(UserModel)
                .where(UserModel.id == send.user_id)
                .values(invitation_sent_at=sent_at, invitation_expires_at=expires_at)
            )
            _add_event(
                session,
                send.user_id,
                event,
                sent_at,
                send.requested_by,
                sendId=send_id,
                expiresAt=expires_at.isoformat(),
            )

    def expire(self, now: datetime) -> tuple[ExpiredInvitation, ...]:
        pending_send = (
            select(InvitationSendModel.id)
            .where(
                InvitationSendModel.user_id == UserModel.id,
                InvitationSendModel.completed_at.is_(None),
            )
            .exists()
        )
        with self._session_factory.begin() as session:
            # No PostgreSQL, um UPDATE simultaneo espera a linha e reavalia a condicao:
            # o mesmo convite nao volta nas duas execucoes.
            rows = session.execute(
                update(UserModel)
                .where(
                    UserModel.status == UserStatus.INVITED.value,
                    UserModel.invitation_expires_at <= now,
                    ~pending_send,
                )
                .values(status=UserStatus.INVITATION_EXPIRED.value)
                .returning(UserModel.id, UserModel.invitation_expires_at)
                .execution_options(synchronize_session=False)
            ).all()

            for user_id, expires_at in rows:
                _add_event(
                    session,
                    user_id,
                    InvitationEventType.EXPIRED,
                    now,
                    None,
                    expiresAt=expires_at.isoformat(),
                )

        return tuple(ExpiredInvitation(user_id, expires_at) for user_id, expires_at in rows)

    def inviter(self, user_id: str | None) -> Inviter | None:
        if user_id is None:
            return None

        with self._session_factory() as session:
            return inviter_of(session.get(UserModel, user_id))

    def list_pending(
        self,
        inviter_id: str,
        status: UserStatus | None,
        offset: int,
        limit: int,
        reach: Reach | None = None,
    ) -> InvitationPage:
        statuses = [status.value] if status else sorted(s.value for s in PENDING_INVITATION_STATUSES)
        filters = [
            UserModel.invited_by == inviter_id,
            UserModel.status.in_(statuses),
            UserModel.invitation_sent_at.is_not(None),
        ]
        if reach is not None and not reach.unrestricted:
            # O vinculo indicado no convite precisa estar no alcance (SPEC-020, D8).
            filters.append(reach_condition(reach))
        with_link = UserOfficialLinkModel.user_id == UserModel.id
        with self._session_factory() as session:
            # Mesmo filtro e mesma juncao na contagem e na pagina, para o total bater.
            total = session.scalar(
                select(func.count())
                .select_from(UserModel)
                .join(UserOfficialLinkModel, with_link)
                .where(*filters)
            )
            rows = session.execute(
                select(UserModel, UserOfficialLinkModel)
                .join(UserOfficialLinkModel, with_link)
                .where(*filters)
                # Do envio mais recente para o mais antigo; o id deixa a paginacao estavel.
                .order_by(UserModel.invitation_sent_at.desc(), UserModel.id)
                .offset(offset)
                .limit(limit)
            ).all()

        return InvitationPage(
            items=tuple(_record(user, link) for user, link in rows), total_items=total or 0
        )

    def check_resend(self, user_id: str, inviter_id: str | None) -> InvitationRecord:
        with self._session_factory() as session:
            user = _manageable(session, user_id, inviter_id)
            _require_pending(user)
            return _record(user, session.get(UserOfficialLinkModel, user_id))

    def prepare_resend(
        self, user_id: str, inviter_id: str | None, now: datetime
    ) -> PreparedInvitation:
        with self._session_factory.begin() as session:
            user = _manageable(session, user_id, inviter_id, lock=True)
            _require_pending(user)

            # Antes da emissao: a Auth API recusa o login de `invitation_expired`, e a
            # senha nova nao valeria (aviso do Henrique de 2026-10-21).
            user.status = UserStatus.INVITED.value

            pending = session.scalar(
                select(InvitationSendModel).where(
                    InvitationSendModel.user_id == user_id,
                    InvitationSendModel.completed_at.is_(None),
                )
            )
            pending = _discard_if_stale(session, pending, now)
            resumed = pending is not None
            if pending is None:
                # Chave nova: a Auth API invalida a senha anterior e emite outra.
                pending = InvitationSendModel(
                    id=str(uuid.uuid4()), user_id=user_id, requested_by=inviter_id, requested_at=now
                )
                session.add(pending)

            return PreparedInvitation(
                user_id=user.id,
                email=user.email,
                send_id=pending.id,
                created_at=user.created_at,
                resumed=resumed,
            )

    def check_cancel(self, user_id: str, inviter_id: str | None) -> InvitationRecord:
        with self._session_factory() as session:
            user = _manageable(session, user_id, inviter_id)
            _cancellable(user, _pending_cancellation(session, user_id))
            return _record(user, session.get(UserOfficialLinkModel, user_id))

    def start_cancellation(
        self, user_id: str, inviter_id: str | None, now: datetime
    ) -> StartedCancellation:
        with self._session_factory.begin() as session:
            user = _manageable(session, user_id, inviter_id, lock=True)
            pending = _pending_cancellation(session, user_id)
            _cancellable(user, pending)

            if user.status == UserStatus.INVITATION_CANCELLED and pending is not None:
                # Repeticao de um resultado desconhecido: mesma chave, nada e alterado.
                return StartedCancellation(cancellation_id=pending.id, resumed=True)

            if pending is not None:
                # Pendente de antes de um novo convite (criterio 19): a chave antiga so
                # repetiria a resposta antiga, sem revogar a senha nova. Uma nova a substitui.
                session.delete(pending)

            # Envio pendente (reenvio que falhou) nao sobrevive ao cancelamento: a chave dele,
            # retomada depois de um novo convite, devolveria a senha ja revogada, e o envio
            # aberto impediria a expiracao.
            session.execute(
                delete(InvitationSendModel).where(
                    InvitationSendModel.user_id == user_id,
                    InvitationSendModel.completed_at.is_(None),
                )
            )

            # Antes da revogacao: o login ja e negado desde aqui (RN-AUTH-01, ADR-026).
            user.status = UserStatus.INVITATION_CANCELLED.value
            cancellation = InvitationCancellationModel(
                id=str(uuid.uuid4()), user_id=user_id, requested_by=inviter_id, requested_at=now
            )
            session.add(cancellation)

            return StartedCancellation(cancellation_id=cancellation.id, resumed=False)

    def confirm_cancellation(self, cancellation_id: str, now: datetime) -> None:
        with self._session_factory.begin() as session:
            cancellation = session.get(
                InvitationCancellationModel, cancellation_id, with_for_update=True
            )
            if cancellation is None or cancellation.revoked_at is not None:
                return

            cancellation.revoked_at = now
            _add_event(
                session,
                cancellation.user_id,
                InvitationEventType.CANCELLED,
                now,
                cancellation.requested_by,
                cancellationId=cancellation_id,
            )

    def start_batch_cancellation(
        self,
        cancellation: BatchCancellation,
        targets: Sequence[InvitationTarget],
        requested_by: str | None,
        now: datetime,
    ) -> tuple[StartedBatchCancellation, ...]:
        with self._session_factory.begin() as session:
            _lock_operation_key(session, cancellation.operation_key)
            confirmed, resumable = _operation_users(session, cancellation)

            # Ja cancelado com a chave e convidado de novo: a repeticao nao alcanca o convite
            # novo (a chave aparece uma vez por usuario).
            candidates = (_pending_in_targets(session, targets) | resumable) - confirmed
            locked = _lock_with_links(session, candidates)
            # Lidos depois da trava: o cancelamento individual tambem trava o usuario antes
            # de mexer no registro dele.
            records = _pending_cancellations(session, candidates)
            resent = _resent_since(session, records)

            started: dict[str, InvitationCancellationModel] = {}
            for user, link in locked:
                own = next(
                    (
                        item
                        for item in records.get(user.id, ())
                        if item.operation_key == cancellation.operation_key
                    ),
                    None,
                )
                status = UserStatus(user.status)
                ids = OfficialLinkIds(link.property_id, link.sector_id, link.job_title_id)
                if status not in PENDING_INVITATION_STATUSES:
                    # Saiu da situacao pendente desde a falha: so o registro da chave sai.
                    if own is not None:
                        session.delete(own)
                    continue
                if own is None and not any(
                    target.covers_invitation(status, ids) for target in targets
                ):
                    continue

                # Reenviado depois da falha: a senha e outra, e a revogacao precisa de uma
                # chave nova, como no cancelamento individual.
                keep = own is not None and own.id not in resent
                for item in records.get(user.id, ()):
                    if not (keep and item is own):
                        session.delete(item)
                if keep and own is not None:
                    started[user.id] = own
                else:
                    started[user.id] = _batch_record(
                        cancellation, str(uuid.uuid4()), user.id, requested_by, now
                    )

            # As exclusoes antes das inclusoes, pelo indice unico da chave com o usuario.
            session.flush()
            session.add_all(started.values())
            sends = _sends(session, started)

            return tuple(
                StartedBatchCancellation(
                    user_id,
                    record.id,
                    sends.get(user_id, frozenset()),
                    record.requested_by,
                    record.requested_at,
                )
                for user_id, record in sorted(started.items())
            )

    def is_unchanged(self, started: StartedBatchCancellation) -> bool:
        with self._session_factory() as session:
            return _is_pending(session.get(UserModel, started.user_id)) and not _was_resent(
                started, _sends(session, [started.user_id])
            )

    def confirm_batch_cancellation(
        self,
        cancellation: BatchCancellation,
        started: Sequence[StartedBatchCancellation],
        now: datetime,
    ) -> BatchCancellationResult:
        with self._session_factory.begin() as session:
            _lock_operation_key(session, cancellation.operation_key)
            user_ids = [item.user_id for item in started]
            # O envio antes do usuario, na mesma ordem de `complete`: um reenvio que termina
            # agora nao trava com o lote.
            _lock_incomplete_sends(session, user_ids)
            users = {user.id: user for user, _ in _lock_with_links(session, user_ids)}
            pending_records = _pending_cancellations(session, user_ids)
            sends = _sends(session, user_ids)

            confirmed = []
            for item in started:
                record = session.get(InvitationCancellationModel, item.cancellation_id)
                # Ja confirmado por uma repeticao simultanea com a mesma chave.
                if record is not None and record.revoked_at is not None:
                    continue
                user = users.get(item.user_id)
                if user is None or not _is_pending(user):
                    if record is not None:
                        session.delete(record)
                    continue
                if _was_resent(item, sends):
                    raise InvitationChangedDuringCancellationError
                if record is None:
                    # Substituido por outro lote, que pode falhar e deixar o convite pendente
                    # numa estrutura ja inativada: este tambem o cancela, e o outro deixa de
                    # ter o que confirmar.
                    for other in pending_records.get(item.user_id, ()):
                        session.delete(other)
                    session.flush()
                    record = _batch_record(
                        cancellation,
                        item.cancellation_id,
                        item.user_id,
                        item.requested_by,
                        item.requested_at,
                    )
                    session.add(record)

                user.status = UserStatus.INVITATION_CANCELLED.value
                record.revoked_at = now
                _add_event(
                    session,
                    item.user_id,
                    InvitationEventType.CANCELLED,
                    now,
                    record.requested_by,
                    cancellationId=record.id,
                    **cancellation.details(),
                )
                confirmed.append(item)

            # Envio incompleto nao sobrevive ao cancelamento (D23), como no individual.
            for ids in batched([item.user_id for item in confirmed], IDS_PER_QUERY):
                session.execute(
                    delete(InvitationSendModel).where(
                        InvitationSendModel.user_id.in_(ids),
                        InvitationSendModel.completed_at.is_(None),
                    )
                )
            session.flush()
            total = session.scalar(
                select(func.count())
                .select_from(InvitationCancellationModel)
                .where(
                    InvitationCancellationModel.operation_key == cancellation.operation_key,
                    InvitationCancellationModel.revoked_at.is_not(None),
                )
            )

            return BatchCancellationResult(tuple(confirmed), total or 0)


def _lock_operation_key(session: Session, operation_key: str) -> None:
    """Serializa as chamadas com a mesma chave, como a repeticao que chega enquanto a
    primeira ainda roda. So no PostgreSQL."""

    if session.get_bind().dialect.name == "postgresql":
        key = f"invitation-cancellation:{operation_key}"
        session.execute(select(func.pg_advisory_xact_lock(func.hashtext(key))))


def _operation_users(
    session: Session, cancellation: BatchCancellation
) -> tuple[set[str], set[str]]:
    """Usuarios com o cancelamento da chave ja confirmado e com ele ainda pendente.

    Recusa a chave usada com outro motivo ou outra origem. Os alvos nao sao gravados e, por
    isso, nao sao comparados (SPEC-010, plano, Pendencias).
    """

    record = InvitationCancellationModel
    rows = session.execute(
        select(
            record.user_id,
            record.revoked_at,
            record.reason,
            record.origin_operation,
            record.origin_resource_type,
            record.origin_resource_id,
        ).where(record.operation_key == cancellation.operation_key)
    ).all()
    origin = cancellation.origin
    expected = (
        cancellation.reason.value,
        origin.operation,
        origin.resource_type,
        origin.resource_id,
    )
    if any(tuple(row[2:]) != expected for row in rows):
        raise OperationKeyConflictError

    return (
        {row.user_id for row in rows if row.revoked_at is not None},
        {row.user_id for row in rows if row.revoked_at is None},
    )


def _pending_in_targets(session: Session, targets: Sequence[InvitationTarget]) -> set[str]:
    statuses = sorted(status.value for status in PENDING_INVITATION_STATUSES)
    user_ids: set[str] = set()
    for block in batched(targets, TARGETS_PER_QUERY):
        user_ids.update(
            session.scalars(
                select(UserModel.id)
                .join(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
                .where(
                    UserModel.status.in_(statuses),
                    or_(*(target_condition(target) for target in block)),
                )
            )
        )

    return user_ids


def _lock_with_links(
    session: Session, user_ids: Iterable[str]
) -> list[tuple[UserModel, UserOfficialLinkModel]]:
    """Usuarios e vinculos travados, sempre na ordem do id, para dois lotes simultaneos nao
    se travarem um ao outro. A situacao e o vinculo sao os de depois da espera."""

    rows: list[tuple[UserModel, UserOfficialLinkModel]] = []
    for ids in batched(sorted(user_ids), IDS_PER_QUERY):
        rows.extend(
            (user, link)
            for user, link in session.execute(
                select(UserModel, UserOfficialLinkModel)
                .join(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
                .where(UserModel.id.in_(ids))
                .order_by(UserModel.id)
                .with_for_update()
            )
        )

    return rows


def _lock_incomplete_sends(session: Session, user_ids: Iterable[str]) -> None:
    for ids in batched(sorted(user_ids), IDS_PER_QUERY):
        session.execute(
            select(InvitationSendModel.id)
            .where(
                InvitationSendModel.user_id.in_(ids),
                InvitationSendModel.completed_at.is_(None),
            )
            .order_by(InvitationSendModel.id)
            .with_for_update()
        )


def _pending_cancellations(
    session: Session, user_ids: Iterable[str]
) -> dict[str, list[InvitationCancellationModel]]:
    records: dict[str, list[InvitationCancellationModel]] = {}
    for ids in batched(sorted(user_ids), IDS_PER_QUERY):
        for record in session.scalars(
            select(InvitationCancellationModel).where(
                InvitationCancellationModel.user_id.in_(ids),
                InvitationCancellationModel.revoked_at.is_(None),
            )
        ):
            records.setdefault(record.user_id, []).append(record)

    return records


def _resent_since(
    session: Session, records: dict[str, list[InvitationCancellationModel]]
) -> set[str]:
    """Registros pendentes cujo convite teve um envio pedido ou concluido depois deles."""

    resent: set[str] = set()
    record_ids = [record.id for items in records.values() for record in items]
    for ids in batched(record_ids, IDS_PER_QUERY):
        resent.update(
            session.scalars(
                select(InvitationCancellationModel.id)
                .join(
                    InvitationSendModel,
                    InvitationSendModel.user_id == InvitationCancellationModel.user_id,
                )
                .where(
                    InvitationCancellationModel.id.in_(ids),
                    or_(
                        InvitationSendModel.requested_at
                        >= InvitationCancellationModel.requested_at,
                        InvitationSendModel.completed_at
                        >= InvitationCancellationModel.requested_at,
                    ),
                )
            )
        )

    return resent


def _sends(session: Session, user_ids: Iterable[str]) -> dict[str, frozenset[tuple[str, bool]]]:
    """Retrato dos envios de cada convite: id e se foi concluido."""

    sends: dict[str, set[tuple[str, bool]]] = {}
    for ids in batched(sorted(user_ids), IDS_PER_QUERY):
        for user_id, send_id, completed_at in session.execute(
            select(
                InvitationSendModel.user_id,
                InvitationSendModel.id,
                InvitationSendModel.completed_at,
            ).where(InvitationSendModel.user_id.in_(ids))
        ):
            sends.setdefault(user_id, set()).add((send_id, completed_at is not None))

    return {user_id: frozenset(items) for user_id, items in sends.items()}


def _batch_record(
    cancellation: BatchCancellation,
    record_id: str,
    user_id: str,
    requested_by: str | None,
    requested_at: datetime,
) -> InvitationCancellationModel:
    return InvitationCancellationModel(
        id=record_id,
        user_id=user_id,
        requested_by=requested_by,
        requested_at=requested_at,
        operation_key=cancellation.operation_key,
        reason=cancellation.reason.value,
        origin_operation=cancellation.origin.operation,
        origin_resource_type=cancellation.origin.resource_type,
        origin_resource_id=cancellation.origin.resource_id,
    )


def _is_pending(user: UserModel | None) -> bool:
    return user is not None and UserStatus(user.status) in PENDING_INVITATION_STATUSES


def _was_resent(
    started: StartedBatchCancellation, sends: dict[str, frozenset[tuple[str, bool]]]
) -> bool:
    return sends.get(started.user_id, frozenset()) != started.sends


def inviter_of(user: UserModel | None) -> Inviter | None:
    """Quem convidou (`UserRef`). O nome e obrigatorio; sem ele, vai o e-mail (decisao de
    2026-10-20). Tambem usado no detalhe e na listagem de usuarios (TASK-USER-006)."""

    if user is None:
        return None
    if user.first_name and user.last_name:
        return Inviter(user_id=user.id, name=f"{user.first_name} {user.last_name}")

    return Inviter(user_id=user.id, name=user.email)


def _manageable(
    session: Session, user_id: str, inviter_id: str | None, *, lock: bool = False
) -> UserModel:
    """Usuario que o solicitante pode reenviar ou cancelar: existe e foi convidado por ele.

    Quem nao convidou recebe 403 antes de saber a situacao (decisao de 2026-10-21).
    """

    user = session.get(UserModel, user_id, with_for_update=lock)
    if user is None:
        raise UserNotFoundError
    if inviter_id is None or user.invited_by != inviter_id:
        raise PermissionDeniedError(INVITATIONS_CREATE)

    return user


def _require_pending(user: UserModel) -> None:
    """Reenvio e cancelamento so em `invited` ou `invitation_expired` (ADR-026)."""

    if UserStatus(user.status) not in PENDING_INVITATION_STATUSES:
        raise UserInvalidStateError


def _pending_cancellation(session: Session, user_id: str) -> InvitationCancellationModel | None:
    return session.scalar(
        select(InvitationCancellationModel).where(
            InvitationCancellationModel.user_id == user_id,
            InvitationCancellationModel.revoked_at.is_(None),
        )
    )


def _cancellable(user: UserModel, pending: InvitationCancellationModel | None) -> None:
    """Cancelado com a revogacao pendente e retomado; ja concluido, e 409."""

    if user.status == UserStatus.INVITATION_CANCELLED and pending is not None:
        return
    _require_pending(user)


def _record(user: UserModel, link: UserOfficialLinkModel) -> InvitationRecord:
    return InvitationRecord(
        user_id=user.id,
        email=user.email,
        status=UserStatus(user.status),
        created_at=user.created_at,
        admission_date=user.admission_date,
        property_id=link.property_id,
        sector_id=link.sector_id,
        job_title_id=link.job_title_id,
        invited_by=user.invited_by,
        sent_at=user.invitation_sent_at,
        expires_at=user.invitation_expires_at,
    )


def _discard_if_stale(
    session: Session, pending: InvitationSendModel | None, now: datetime
) -> InvitationSendModel | None:
    """Envio pendente com mais de 24 h: a mesma chave devolveria a senha ja vencida.

    Ele e descartado, e a repeticao emite com chave nova (RN-AUTH-39, decisao de
    2026-10-21 na revisao do Henrique).
    """

    if pending is None:
        return None

    requested_at = pending.requested_at
    if requested_at.tzinfo is None:
        requested_at = requested_at.replace(tzinfo=UTC)
    if requested_at + TEMPORARY_PASSWORD_VALIDITY > now:
        return pending

    session.delete(pending)
    session.flush()
    return None


def _classify(
    session: Session,
    request: InvitationRequest,
    inviter_id: str | None,
    check_roles: bool = True,
) -> tuple[UserModel | None, InvitationSendModel | None]:
    """E-mail em uso (RN-AUTH-02) e cargo sem perfil (ADR-030).

    Devolve o usuario a reaproveitar (convite cancelado ou envio pendente) e o envio
    pendente do mesmo autor, quando a chamada e uma repeticao.
    """

    user = session.scalar(select(UserModel).where(UserModel.email == request.email))
    pending: InvitationSendModel | None = None

    if user is not None:
        status = UserStatus(user.status)
        if status in EMAIL_IN_USE_STATUSES:
            raise EmailAlreadyInUseError
        if status == UserStatus.INACTIVE:
            raise EmailBelongsToInactiveUserError
        # Cancelamento sem a revogacao confirmada: o novo convite espera a repeticao dele,
        # que grava o historico e derruba as sessoes antigas (decisao de 2026-10-21).
        if status == UserStatus.INVITATION_CANCELLED and _pending_cancellation(session, user.id):
            raise InvitationAlreadyPendingError
        if status in PENDING_INVITATION_STATUSES:
            pending = session.scalar(
                select(InvitationSendModel).where(
                    InvitationSendModel.user_id == user.id,
                    InvitationSendModel.completed_at.is_(None),
                )
            )
            # Convite ja enviado (mesmo com reenvio pendente), ou envio pendente de outro
            # autor: convite pendente. So retoma o envio inicial que falhou.
            if (
                pending is None
                or pending.requested_by != inviter_id
                or user.invitation_sent_at is not None
            ):
                raise InvitationAlreadyPendingError

    if not check_roles:
        return user, pending

    has_roles = session.scalar(
        select(JobTitleRoleModel.role_code)
        .where(JobTitleRoleModel.job_title_id == request.job_title_id)
        .limit(1)
    )
    if has_roles is None:
        raise JobTitleWithoutRolesError

    return user, pending


def _add_event(
    session: Session,
    user_id: str,
    event: InvitationEventType,
    occurred_at: datetime,
    actor_id: str | None,
    **details: Any,
) -> None:
    """Evento do historico do convite, sem a senha temporaria (ADR-026)."""

    session.add(
        InvitationEventModel(
            id=str(uuid.uuid4()),
            user_id=user_id,
            type=event.value,
            occurred_at=occurred_at,
            actor_id=actor_id,
            details=details or None,
        )
    )


def _replace_link(session: Session, user_id: str, request: InvitationRequest) -> None:
    link = session.get(UserOfficialLinkModel, user_id)
    if link is None:
        session.add(
            UserOfficialLinkModel(
                user_id=user_id,
                property_id=request.property_id,
                sector_id=request.sector_id,
                job_title_id=request.job_title_id,
            )
        )
        return

    link.property_id = request.property_id
    link.sector_id = request.sector_id
    link.job_title_id = request.job_title_id


def _copy_job_title_roles(session: Session, user_id: str, job_title_id: str) -> None:
    """Copia os perfis do cargo; mudar o cargo depois nao altera o convidado (ADR-030)."""

    session.execute(delete(UserRoleModel).where(UserRoleModel.user_id == user_id))
    codes = session.scalars(
        select(JobTitleRoleModel.role_code).where(JobTitleRoleModel.job_title_id == job_title_id)
    )
    session.add_all(UserRoleModel(user_id=user_id, role_code=code) for code in codes)
