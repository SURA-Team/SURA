"""Repositorio PostgreSQL do convite de funcionario (TASK-USER-005)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    EmailAlreadyInUseError,
    EmailBelongsToInactiveUserError,
    InvitationAlreadyPendingError,
    JobTitleWithoutRolesError,
    PermissionDeniedError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.domain.invitation import (
    EMAIL_IN_USE_STATUSES,
    PENDING_INVITATION_STATUSES,
    ExpiredInvitation,
    InvitationEventType,
    InvitationPage,
    InvitationRecord,
    InvitationRequest,
    Inviter,
    PreparedInvitation,
    StartedCancellation,
)
from users_api.domain.permissions import INVITATIONS_CREATE
from users_api.domain.scope import Reach
from users_api.domain.user import UserStatus
from users_api.infrastructure.database import (
    InvitationCancellationModel,
    InvitationEventModel,
    InvitationSendModel,
    JobTitleRoleModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
)
from users_api.infrastructure.scope_conditions import reach_condition

# Validade da senha temporaria, fixa e definida pela Auth API (RN-AUTH-39).
TEMPORARY_PASSWORD_VALIDITY = timedelta(hours=24)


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


def inviter_of(user: UserModel | None) -> Inviter | None:
    """Quem convidou (`UserRef`). O nome e obrigatorio; sem ele, vai o e-mail (decisao de
    2026-10-20). Tambem usado no detalhe e na listagem de usuarios (TASK-USER-006)."""

    if user is None:
        return None
    if user.first_name and user.last_name:
        return Inviter(user_id=user.id, name=f"{user.first_name} {user.last_name}")

    return Inviter(user_id=user.id, name=user.email, name_is_email=True)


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
    **details: str,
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
