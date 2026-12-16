"""Repositorio PostgreSQL do perfil proprio e do autocadastro (TASK-USER-021)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    CpfAlreadyInUseError,
    CpfAttemptsExceededError,
    CpfRefusalsUnavailableError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.application.ports.permission_resolver import AccessTokenRejectedError
from users_api.application.ports.self_registration import ProfilePrevious
from users_api.domain.cpf_refusal_window import CpfRefusalWindow
from users_api.domain.registration import (
    PersonalAddress,
    PersonalData,
    ProfileUpdate,
    Registration,
    _Unset,
)
from users_api.domain.user import UserStatus
from users_api.infrastructure.database import UserModel


class PostgresSelfProfileRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def start_registration(self, user_id: str) -> bool:
        # Condicional na propria atualizacao: duas requisicoes simultaneas nao mudam a
        # situacao duas vezes, e so a que mudou registra a auditoria.
        with self._session_factory.begin() as session:
            result = session.execute(
                update(UserModel)
                .where(UserModel.id == user_id, UserModel.status == UserStatus.INVITED.value)
                .values(status=UserStatus.REGISTRATION_PENDING.value)
            )

        return bool(result.rowcount)

    def personal_data(self, user_id: str) -> PersonalData | None:
        with self._session_factory() as session:
            model = session.get(UserModel, user_id)
            if model is None:
                return None

            return PersonalData(
                cpf=model.cpf,
                phone=model.phone,
                address=_address(model),
                photo_file_id=model.photo_file_id,
                registered_at=model.registered_at,
                birth_date=model.birth_date,
            )

    def update_profile(
        self,
        user_id: str,
        update: ProfileUpdate,
        before_commit: Callable[[], None] | None = None,
    ) -> ProfilePrevious:
        with self._session_factory.begin() as session:
            model = session.get(UserModel, user_id, with_for_update=True)
            if model is None:
                # Token valido, mas o usuario nao existe aqui: sessao inconsistente (401).
                raise AccessTokenRejectedError
            if model.status != UserStatus.ACTIVE.value:
                raise UserInvalidStateError

            previous = ProfilePrevious(
                phone=model.phone,
                birth_date=model.birth_date,
                photo_file_id=model.photo_file_id,
            )
            if not isinstance(update.phone, _Unset):
                model.phone = update.phone
            if not isinstance(update.address, _Unset):
                address = update.address
                model.address_postal_code = address.postal_code
                model.address_street = address.street
                model.address_number = address.number
                model.address_complement = address.complement
                model.address_district = address.district
                model.address_city = address.city
                model.address_state = address.state
            if not isinstance(update.photo_file_id, _Unset):
                model.photo_file_id = update.photo_file_id
            if not isinstance(update.birth_date, _Unset):
                model.birth_date = update.birth_date
            if before_commit is not None:
                session.flush()
                before_commit()

            return previous

    def complete(
        self,
        user_id: str,
        registration: Registration,
        now: datetime,
        before_commit: Callable[[], None],
    ) -> None:
        # A recusa por CPF em uso e contada nesta mesma transacao, que segura o
        # `FOR UPDATE` da linha do usuario: uma chamada simultanea so le o contador depois
        # da confirmacao, ja com a recusa, e nao passa do limite (ADR-057). Nada do
        # autocadastro foi atribuido quando a recusa e gravada.
        cpf_refused = False
        refusals = 0
        try:
            with self._session_factory.begin() as session:
                model = session.get(UserModel, user_id, with_for_update=True)
                if model is None:
                    raise UserNotFoundError
                if model.status != UserStatus.REGISTRATION_PENDING.value:
                    raise UserInvalidStateError

                # O limite vem antes de consultar o CPF (ADR-057, item 2).
                window = _refusal_window(model)
                if window.is_blocked(now):
                    raise CpfAttemptsExceededError(window.retry_after_seconds(now))

                cpf_owner = session.scalar(
                    select(UserModel.id).where(
                        UserModel.cpf == registration.cpf, UserModel.id != user_id
                    )
                )
                if cpf_owner is not None:
                    cpf_refused = True
                    refused = window.register_refusal(now)
                    model.cpf_refusals_count = refused.count
                    model.cpf_refusals_window_started_at = refused.started_at
                    refusals = refused.count
                else:
                    self._fill(model, registration, now)
                    session.flush()
                    before_commit()
        except IntegrityError as exc:
            if cpf_refused:
                # So o contador mudou: sem grava-lo, nao ha resposta 409 (*fail closed*).
                raise CpfRefusalsUnavailableError from exc
            # Outro autocadastro gravou o mesmo CPF entre a conferencia e a confirmacao.
            # Tambem conta como recusa, numa transacao propria.
            raise CpfAlreadyInUseError(self._register_cpf_refusal(user_id, now)) from exc
        except SQLAlchemyError as exc:
            if cpf_refused:
                raise CpfRefusalsUnavailableError from exc
            raise

        if cpf_refused:
            raise CpfAlreadyInUseError(refusals)

    @staticmethod
    def _fill(model: UserModel, registration: Registration, now: datetime) -> None:
        address = registration.address
        model.first_name = registration.first_name
        model.last_name = registration.last_name
        model.cpf = registration.cpf
        model.phone = registration.phone
        model.address_postal_code = address.postal_code
        model.address_street = address.street
        model.address_number = address.number
        model.address_complement = address.complement
        model.address_district = address.district
        model.address_city = address.city
        model.address_state = address.state
        model.photo_file_id = registration.photo_file_id
        model.registered_at = now
        model.status = UserStatus.ACTIVE.value

    def _register_cpf_refusal(self, user_id: str, now: datetime) -> int:
        """Conta a recusa e devolve as recusas na janela; sem gravar, nao ha resposta 409
        (*fail closed*, ADR-057, item 3)."""

        try:
            with self._session_factory.begin() as session:
                model = session.get(UserModel, user_id, with_for_update=True)
                if model is None:
                    raise CpfRefusalsUnavailableError
                window = _refusal_window(model).register_refusal(now)
                model.cpf_refusals_count = window.count
                model.cpf_refusals_window_started_at = window.started_at
        except SQLAlchemyError as exc:
            raise CpfRefusalsUnavailableError from exc

        return window.count


def _refusal_window(model: UserModel) -> CpfRefusalWindow:
    started_at = model.cpf_refusals_window_started_at
    # O SQLite dos testes devolve o horario sem fuso; o gravado e sempre UTC.
    if started_at is not None and started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=UTC)

    return CpfRefusalWindow(count=model.cpf_refusals_count or 0, started_at=started_at)


def _address(model: UserModel) -> PersonalAddress | None:
    if model.address_postal_code is None:
        return None

    return PersonalAddress(
        postal_code=model.address_postal_code,
        street=model.address_street or "",
        district=model.address_district or "",
        city=model.address_city or "",
        state=model.address_state or "",
        number=model.address_number,
        complement=model.address_complement,
    )
