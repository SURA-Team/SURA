"""Perfil proprio e autocadastro do primeiro acesso (TASK-USER-021, FEAT-USER-013).

As duas operacoes so exigem autenticacao. O usuario e o da claim `sub` do token: sem
ela, a requisicao e tratada como token recusado.

A passagem de `invited` a `registration_pending` (ADR-026) acontece na primeira chamada a
uma das duas operacoes, que e a primeira que o aplicativo faz depois da troca da senha
temporaria; a sessao restrita e negada antes, pela Auth API.

Os nomes do vinculo oficial vem de Estrutura com o token do proprio usuario. Quando
Estrutura recusa ou nao responde, o perfil sai sem `officialLink` e sem `manager`, para
nao travar o primeiro acesso de quem ainda nao tem permissao de leitura de Estrutura.

Depois do commit de `completeMyRegistration`, o Chat recebe a situacao e a lotacao do
usuario (`syncChatMember`, SPEC-022), como melhor esforco.

Com foto de perfil, as respostas do proprio perfil trazem `photoStatus`, consultado no
Servico de Arquivos a cada resposta (SPEC-017, FR-010); sem resposta de Arquivos, o
campo e omitido e o perfil sai normalmente.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from users_api.application.errors import CpfAlreadyInUseError, CpfAttemptsExceededError
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.chat_member_sync import ChatMemberState, ChatMemberSync
from users_api.application.ports.invitation import (
    StructureDirectory,
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.application.ports.permission_resolver import AccessTokenRejectedError
from users_api.application.ports.self_registration import (
    ProfilePhotoLinks,
    ProfilePhotoStatuses,
    ProfilePrevious,
    SelfProfileRepository,
)
from users_api.application.ports.user_directory import UserDirectory
from users_api.application.user_queries import UserView
from users_api.domain.audit import AuditAction, AuditCategory, AuditEvent
from users_api.domain.permissions import Principal
from users_api.domain.registration import (
    PersonalData,
    ProfileUpdate,
    Registration,
    _Unset,
)


@dataclass(frozen=True, slots=True)
class SelfProfileView:
    """O proprio usuario, com os dados pessoais que so ele ve em `getMyProfile`."""

    view: UserView
    personal: PersonalData
    # `approved`, `verifying` ou `rejected`; None sem foto ou sem resposta de Arquivos.
    photo_status: str | None = None


class SelfRegistrationService:
    def __init__(
        self,
        repository: SelfProfileRepository,
        users: UserDirectory,
        structure: StructureDirectory,
        audit_trail: AuditTrail,
        chat_members: ChatMemberSync,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._users = users
        self._structure = structure
        self._audit_trail = audit_trail
        self._chat_members = chat_members
        self._clock = clock or (lambda: datetime.now(UTC))

    def my_profile(
        self,
        principal: Principal,
        access_token: str,
        correlation_id: str | None,
        photo_statuses: ProfilePhotoStatuses | None = None,
    ) -> SelfProfileView:
        """`getMyProfile`, em qualquer situacao que permita sessao."""

        user_id = _user_id(principal)
        self._start_registration(user_id, correlation_id)

        return self._view(user_id, access_token, correlation_id, photo_statuses)

    def complete(
        self,
        principal: Principal,
        registration: Registration,
        photo_links: ProfilePhotoLinks,
        access_token: str,
        correlation_id: str | None,
        photo_statuses: ProfilePhotoStatuses | None = None,
    ) -> SelfProfileView:
        """`completeMyRegistration`: grava os dados e passa o usuario a `active`.

        A foto, quando informada, e vinculada ao perfil no Servico de Arquivos antes da
        confirmacao: se o vinculo falhar, nada e gravado. Depois do commit, o Chat recebe
        o estado atual do usuario, lido depois do momento informado em `effectiveAt`.

        Cada recusa por CPF em uso e cada recusa pelo limite de tentativas sao auditadas,
        sem o CPF (ADR-057, item 4).
        """

        user_id = _user_id(principal)
        self._start_registration(user_id, correlation_id)

        def link_photo() -> None:
            if registration.photo_file_id is not None:
                photo_links.link(registration.photo_file_id, user_id)

        try:
            self._repository.complete(user_id, registration, self._clock(), link_photo)
        except CpfAlreadyInUseError as exc:
            self._record_refusal(
                AuditAction.USER_REGISTRATION_CPF_REFUSED,
                user_id,
                correlation_id,
                {}
                if exc.refusals_in_window is None
                else {"refusalsInWindow": exc.refusals_in_window},
            )
            raise
        except CpfAttemptsExceededError as exc:
            self._record_refusal(
                AuditAction.USER_REGISTRATION_ATTEMPTS_EXCEEDED,
                user_id,
                correlation_id,
                {"retryAfterSeconds": exc.retry_after_seconds},
            )
            raise
        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=AuditAction.USER_REGISTRATION_COMPLETED,
                resource_type="user",
                resource_id=user_id,
                user_id=user_id,
                correlation_id=correlation_id,
                # Sem CPF, telefone ou endereco em texto claro.
                metadata={"withPhoto": registration.photo_file_id is not None},
            )
        )

        # O momento e tomado antes da leitura do estado: o estado enviado e sempre tao ou
        # mais novo que o `effectiveAt`, e um aviso atrasado nao desfaz um mais novo.
        effective_at = self._clock()
        profile = self._view(user_id, access_token, correlation_id, photo_statuses)
        state = ChatMemberState.from_record(profile.view.record, effective_at)
        if state is not None:
            self._chat_members.sync(state, correlation_id)

        return profile

    def update_profile(
        self,
        principal: Principal,
        update: ProfileUpdate,
        access_token: str,
        correlation_id: str | None,
        photo_links: ProfilePhotoLinks | None = None,
        photo_statuses: ProfilePhotoStatuses | None = None,
    ) -> SelfProfileView:
        """`updateMyProfile`: altera so os campos enviados; exige a situacao `active`.

        Uma foto nova e vinculada ao perfil no Servico de Arquivos antes da confirmacao,
        com as mesmas recusas de `completeMyRegistration`: se o vinculo falhar, nada muda
        (D5 do plano da SPEC-017). A auditoria registra o valor anterior e o novo, sem CPF
        nem endereco em texto claro.
        """

        user_id = _user_id(principal)
        new_photo = update.photo_file_id
        link_photo = None
        if photo_links is not None and isinstance(new_photo, str):

            def link_photo() -> None:
                photo_links.link(new_photo, user_id)

        previous = self._repository.update_profile(user_id, update, link_photo)
        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=AuditAction.USER_PROFILE_UPDATED,
                resource_type="user",
                resource_id=user_id,
                user_id=user_id,
                correlation_id=correlation_id,
                metadata=_profile_update_metadata(update, previous),
            )
        )

        return self._view(user_id, access_token, correlation_id, photo_statuses)

    def _record_refusal(
        self,
        action: AuditAction,
        user_id: str,
        correlation_id: str | None,
        metadata: dict[str, object],
    ) -> None:
        """Recusa do autocadastro ligada ao limite de CPF em uso (ADR-057), sem o CPF."""

        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=action,
                resource_type="user",
                resource_id=user_id,
                user_id=user_id,
                correlation_id=correlation_id,
                success=False,
                category=AuditCategory.SECURITY,
                metadata=metadata,
            )
        )

    def _start_registration(self, user_id: str, correlation_id: str | None) -> None:
        if self._repository.start_registration(user_id):
            self._audit_trail.record(
                AuditEvent(
                    event_id=str(uuid.uuid4()),
                    action=AuditAction.USER_REGISTRATION_STARTED,
                    resource_type="user",
                    resource_id=user_id,
                    user_id=user_id,
                    correlation_id=correlation_id,
                )
            )

    def _view(
        self,
        user_id: str,
        access_token: str,
        correlation_id: str | None,
        photo_statuses: ProfilePhotoStatuses | None = None,
    ) -> SelfProfileView:
        record = self._users.get(user_id)
        personal = self._repository.personal_data(user_id)
        if record is None or personal is None:
            # O token e valido, mas o usuario nao existe aqui: sessao inconsistente.
            raise AccessTokenRejectedError

        photo_status = None
        if photo_statuses is not None and personal.photo_file_id is not None:
            photo_status = photo_statuses.status(personal.photo_file_id)

        if record.link is None:
            return SelfProfileView(UserView(record, None, None), personal, photo_status)

        link = record.link
        try:
            names = self._structure.names(
                [link.property_id],
                [link.sector_id],
                [link.job_title_id],
                access_token,
                correlation_id,
            )
        except (StructureReadDeniedError, StructureUnavailableError):
            return SelfProfileView(UserView(record, None, None), personal, photo_status)

        view = UserView(
            record,
            names.link(link.property_id, link.sector_id, link.job_title_id),
            names.managers.get(link.property_id),
        )

        return SelfProfileView(view, personal, photo_status)


def _user_id(principal: Principal) -> str:
    if not principal.user_id:
        raise AccessTokenRejectedError

    return principal.user_id


def _profile_update_metadata(update: ProfileUpdate, previous: ProfilePrevious) -> dict[str, object]:
    """Campos alterados e o anterior/novo de cada um, sem o endereco (nunca em texto claro)."""

    fields: list[str] = []
    changes: dict[str, object] = {}
    if not isinstance(update.phone, _Unset):
        fields.append("phone")
        changes["phone"] = {"from": previous.phone, "to": update.phone}
    if not isinstance(update.address, _Unset):
        # So registra que o endereco mudou; os valores nao vao para a auditoria.
        fields.append("address")
    if not isinstance(update.photo_file_id, _Unset):
        fields.append("photoFileId")
        changes["photoFileId"] = {"from": previous.photo_file_id, "to": update.photo_file_id}
    if not isinstance(update.birth_date, _Unset):
        fields.append("birthDate")
        changes["birthDate"] = {
            "from": previous.birth_date.isoformat() if previous.birth_date is not None else None,
            "to": update.birth_date.isoformat() if update.birth_date is not None else None,
        }

    return {"fields": fields, "changes": changes}
