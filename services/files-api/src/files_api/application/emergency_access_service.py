"""Acesso de emergencia do `admin` (SPEC-002, FR-011, FR-015 e FR-018; ADR-054, item 5).

Abre na hora, com motivo, por 1 hora, sem prorrogacao, e vale para a pasta e todas as
subpastas dela (revisao de 2026-12-13). A abertura vai para "Acesso
excepcional a arquivos"; o fim e registrado pela rotina (R5). Os responsaveis da
unidade dona sao avisados (D4): sem a lista deles, a abertura e recusada, para nao haver
emergencia sem aviso (SC-004).
"""

from __future__ import annotations

from dataclasses import dataclass

from files_api.application.errors import (
    AccessSourceUnavailableError,
    EmergencyAccessNotFoundError,
    FolderAccessDeniedError,
    InvalidFileInputError,
    PermissionDeniedError,
)
from files_api.application.file_notifications import (
    emergency_event_key,
    emergency_events,
)
from files_api.application.folder_access import FolderAccess, new_id
from files_api.application.folder_service import actor_id
from files_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
)
from files_api.application.ports.organization_directory import OrganizationDirectory
from files_api.application.ports.user_access_directory import (
    DirectoryUnavailableError,
    UserAccessDirectory,
)
from files_api.domain.access import DenialReason, InvalidReasonError, normalize_reason
from files_api.domain.access_audit import AccessAuditAction
from files_api.domain.emergency_access import EmergencyAccess
from files_api.domain.permissions import FILES_READ, Principal


@dataclass(frozen=True, slots=True)
class EmergencyAccessView:
    access: EmergencyAccess
    active: bool
    opened_by_name: str | None = None


class EmergencyAccessService:
    def __init__(
        self,
        access: FolderAccess,
        users: UserAccessDirectory,
        organization: OrganizationDirectory,
        time_zone: str,
        notifications: ImmediateNotificationPublishing | None = None,
    ) -> None:
        self._access = access
        self._folders = access.folders
        self._users = users
        self._organization = organization
        self._time_zone = time_zone
        self._notifications = notifications

    def open(
        self,
        principal: Principal,
        folder_id: str,
        raw_reason: str,
        correlation_id: str | None,
    ) -> EmergencyAccessView:
        if not principal.has_unrestricted(FILES_READ):
            raise PermissionDeniedError(FILES_READ)
        actor = actor_id(principal)
        try:
            reason = normalize_reason(raw_reason)
        except InvalidReasonError as error:
            raise InvalidFileInputError("reason") from error
        folder = self._access.folder_or_404(folder_id)

        context = self._access.context(principal, correlation_id, for_management=True)
        if not context.is_admin:
            if not context.roles_known:
                raise AccessSourceUnavailableError
            raise FolderAccessDeniedError(DenialReason.ADMIN_ONLY.value)

        now = self._access.clock()
        emergency = EmergencyAccess.open(
            emergency_id=new_id("emergency"),
            folder_id=folder.folder_id,
            opened_by_id=actor,
            reason=reason,
            now=now,
        )
        try:
            managers = self._organization.get_unit_managers(
                folder.owner.property_id, folder.owner.sector_id, correlation_id
            )
        except DirectoryUnavailableError as error:
            raise AccessSourceUnavailableError from error
        events = emergency_events(emergency, folder.name, managers, self._time_zone)
        self._folders.open_emergency(emergency, events)
        self._access.record(
            AccessAuditAction.EMERGENCY_OPENED,
            actor,
            "emergencyAccess",
            emergency.emergency_id,
            now,
            correlation_id,
            folder_id=folder.folder_id,
            details={"reason": reason, "expiresAt": emergency.expires_at.isoformat()},
        )
        if events and self._notifications is not None:
            self._notifications.publish_now([emergency_event_key(emergency.emergency_id)])
        return self._view(emergency, now, correlation_id)

    def get(
        self,
        principal: Principal,
        folder_id: str,
        emergency_id: str,
        correlation_id: str | None,
    ) -> EmergencyAccessView:
        actor = actor_id(principal)
        folder = self._access.folder_or_404(folder_id)
        emergency = self._folders.get_emergency(emergency_id)
        if emergency is None or emergency.folder_id != folder.folder_id:
            raise EmergencyAccessNotFoundError
        if emergency.opened_by_id != actor:
            context = self._access.context(principal, correlation_id, for_management=True)
            self._access.require_manager(context, folder.owner)
        return self._view(emergency, self._access.clock(), correlation_id)

    def _view(
        self, emergency: EmergencyAccess, now, correlation_id: str | None
    ) -> EmergencyAccessView:
        name = None
        try:
            name = self._users.lookup_users([emergency.opened_by_id], correlation_id).get(
                emergency.opened_by_id
            )
        except DirectoryUnavailableError:
            pass
        return EmergencyAccessView(
            access=emergency, active=emergency.is_active(now), opened_by_name=name
        )
