"""Repositorio PostgreSQL da reativacao de usuario (SPEC-016, ADR-056)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    IdempotencyKeyReusedError,
    JobTitleWithoutRolesError,
    ReactivationSupersededError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.domain.reactivation import (
    ConfirmedReactivation,
    PendingReactivation,
    ReactivationRequest,
    is_expired,
    is_reactivatable,
    status_after_reactivation,
)
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.database import (
    JobTitleRoleModel,
    UserInactivationModel,
    UserModel,
    UserOfficialLinkHistoryModel,
    UserOfficialLinkModel,
    UserReactivationModel,
)
from users_api.infrastructure.postgres_invitation_repository import (
    _copy_job_title_roles,
)


class PostgresReactivationRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def check(self, request: ReactivationRequest, now: datetime) -> PendingReactivation | None:
        with self._session_factory() as session:
            _, known = _classify(session, request)

            return _pending(known) if known is not None and _is_usable(known, now) else None

    def prepare(
        self, request: ReactivationRequest, requested_by: str, now: datetime
    ) -> PendingReactivation:
        with self._session_factory.begin() as session:
            _lock(session, request.user_id)
            user, known = _classify(session, request)
            if known is not None and known.confirmed_at is not None:
                # Concluida por uma repeticao simultanea da mesma chave.
                return _pending(known)

            # Tambem na retomada: o cargo pode ter perdido os perfis (RN-AUTH-12).
            if not _job_title_roles(session, request.link.job_title_id):
                raise JobTitleWithoutRolesError
            if known is not None and _is_usable(known, now):
                return _pending(known)

            if known is not None:
                # Vencida ou substituida: a chave e unica por usuario, e o `id` antigo
                # devolveria a senha ja vencida. Descartada, como o envio do convite.
                session.delete(known)
                session.flush()

            # No maximo uma pendente por usuario: outra chave substitui a anterior.
            session.execute(
                update(UserReactivationModel)
                .where(
                    UserReactivationModel.user_id == request.user_id,
                    UserReactivationModel.confirmed_at.is_(None),
                    UserReactivationModel.superseded_at.is_(None),
                )
                .values(superseded_at=now)
            )
            reactivation = UserReactivationModel(
                id=str(uuid.uuid4()),
                user_id=request.user_id,
                idempotency_key=request.idempotency_key,
                property_id=request.link.property_id,
                sector_id=request.link.sector_id,
                job_title_id=request.link.job_title_id,
                requested_by=requested_by,
                requested_at=now,
                previous_status=UserStatus.INACTIVE.value,
                # O inativo nao conclui o autocadastro: a situacao de volta nao muda ate a
                # confirmacao.
                new_status=status_after_reactivation(
                    registration_completed=_full_name(user) is not None
                ).value,
            )
            session.add(reactivation)

            return _pending(reactivation, resumed=False)

    def confirm(self, pending: PendingReactivation, now: datetime) -> ConfirmedReactivation:
        with self._session_factory.begin() as session:
            _lock(session, pending.user_id)
            user = session.get(UserModel, pending.user_id, with_for_update=True)
            reactivation = session.get(UserReactivationModel, pending.reactivation_id)
            if user is None or reactivation is None:
                raise ReactivationSupersededError
            if reactivation.confirmed_at is not None:
                return _confirmed(user, reactivation, (), repeated=True)
            if reactivation.superseded_at is not None or not _can_reactivate(session, user):
                raise ReactivationSupersededError

            job_title_id = reactivation.job_title_id
            roles = _job_title_roles(session, job_title_id)
            if not roles:
                raise JobTitleWithoutRolesError

            _renew_link(session, user.id, _link_of(reactivation), now)
            # Os perfis de antes saem, inclusive o `admin` (ADR-056, item 7).
            _copy_job_title_roles(session, user.id, job_title_id)
            user.status = reactivation.new_status
            reactivation.confirmed_at = now

            return _confirmed(user, reactivation, roles, repeated=False)


def _lock(session: Session, user_id: str) -> None:
    """Serializa as reativacoes do mesmo usuario, para a confirmacao nao concorrer com a
    substituicao da pendente. So no PostgreSQL."""

    if session.get_bind().dialect.name == "postgresql":
        session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(f"user-reactivation:{user_id}")))
        )


def _classify(
    session: Session, request: ReactivationRequest
) -> tuple[UserModel, UserReactivationModel | None]:
    """O usuario e a reativacao gravada com a chave do pedido, em qualquer estado; ou a
    recusa."""

    user = session.get(UserModel, request.user_id)
    if user is None:
        raise UserNotFoundError

    known = session.scalar(
        select(UserReactivationModel).where(
            UserReactivationModel.user_id == request.user_id,
            UserReactivationModel.idempotency_key == request.idempotency_key,
        )
    )
    if known is not None:
        if not request.same_link(_link_of(known)):
            raise IdempotencyKeyReusedError
        if known.confirmed_at is not None:
            return user, known

    if not _can_reactivate(session, user):
        raise UserInvalidStateError

    return user, known


def _can_reactivate(session: Session, user: UserModel) -> bool:
    """So o inativo com a inativacao concluida (research D15).

    Sem `revoked_at`, a inativacao espera a revogacao das sessoes ou a definicao de outro
    responsavel: reativar antes manteria a responsabilidade de propriedade (RN-ORG-112).
    """

    if not is_reactivatable(user.status):
        return False

    unfinished = session.scalar(
        select(UserInactivationModel.id)
        .where(
            UserInactivationModel.user_id == user.id,
            UserInactivationModel.revoked_at.is_(None),
        )
        .limit(1)
    )

    return unfinished is None


def _is_usable(reactivation: UserReactivationModel, now: datetime) -> bool:
    """Concluida, ou pendente que ainda pode ser retomada."""

    if reactivation.confirmed_at is not None:
        return True

    return reactivation.superseded_at is None and not is_expired(reactivation.requested_at, now)


def _pending(reactivation: UserReactivationModel, *, resumed: bool = True) -> PendingReactivation:
    return PendingReactivation(
        reactivation_id=reactivation.id,
        user_id=reactivation.user_id,
        link=_link_of(reactivation),
        resumed=resumed,
        confirmed=reactivation.confirmed_at is not None,
    )


def _confirmed(
    user: UserModel,
    reactivation: UserReactivationModel,
    roles: tuple[str, ...],
    *,
    repeated: bool,
) -> ConfirmedReactivation:
    status = UserStatus(reactivation.new_status)

    return ConfirmedReactivation(
        user_id=user.id,
        status=status,
        # Na repeticao, o autocadastro pode ter sido concluido depois: a resposta continua a
        # mesma, com o cadastro pendente e sem nome.
        name=_full_name(user) if status is UserStatus.ACTIVE else None,
        roles=roles,
        reactivated_at=reactivation.confirmed_at,
        repeated=repeated,
    )


def _full_name(user: UserModel) -> str | None:
    """Nome do autocadastro; so quem o concluiu tem nome.

    E o criterio do servico para o cadastro concluido. O `registered_at` nao serve: a carga
    local cria usuarios ativos sem ele.
    """

    if not user.first_name or not user.last_name:
        return None

    return f"{user.first_name} {user.last_name}"


def _link_of(reactivation: UserReactivationModel) -> OfficialLinkIds:
    return OfficialLinkIds(
        reactivation.property_id, reactivation.sector_id, reactivation.job_title_id
    )


def _job_title_roles(session: Session, job_title_id: str) -> tuple[str, ...]:
    return tuple(
        session.scalars(
            select(JobTitleRoleModel.role_code)
            .where(JobTitleRoleModel.job_title_id == job_title_id)
            .order_by(JobTitleRoleModel.role_code)
        )
    )


def _renew_link(session: Session, user_id: str, target: OfficialLinkIds, now: datetime) -> None:
    """Encerra no historico o vinculo que a inativacao deixou gravado e grava o novo, que e
    sempre outro, mesmo igual ao anterior (RN-USER-86 e RN-USER-87, research D3)."""

    link = session.get(UserOfficialLinkModel, user_id)
    if link is None:
        link = UserOfficialLinkModel(user_id=user_id)
        session.add(link)
    else:
        ended_at = session.scalar(
            select(func.max(UserInactivationModel.requested_at)).where(
                UserInactivationModel.user_id == user_id
            )
        )
        session.add(
            UserOfficialLinkHistoryModel(
                id=str(uuid.uuid4()),
                user_id=user_id,
                property_id=link.property_id,
                sector_id=link.sector_id,
                job_title_id=link.job_title_id,
                # O vinculo terminou na inativacao (RN-USER-82), que nao guarda o autor.
                # Sem o registro dela, como na carga local, vale a data da reativacao.
                ended_at=ended_at or now,
                ended_by=None,
            )
        )

    link.property_id = target.property_id
    link.sector_id = target.sector_id
    link.job_title_id = target.job_title_id
