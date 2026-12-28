"""Regra de acesso as pastas aplicada nas operacoes (SPEC-002; ADR-054, itens 1 a 9).

Ponto unico entre os casos de uso e o `AccessEvaluator`: monta o contexto de quem
consulta, carrega as concessoes e as emergencias e traduz a negacao em erro (403
`FOLDER_ACCESS_DENIED` com o motivo, ou 503 quando a negacao dependeu de uma fonte que
nao respondeu). Tambem registra na auditoria cada arquivo acessado pela emergencia.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from files_api.application.access_context_service import AccessContextService
from files_api.application.errors import (
    AccessSourceUnavailableError,
    FolderAccessDeniedError,
    FolderNotFoundError,
)
from files_api.application.ports.access_audit_log import AccessAuditLog
from files_api.application.ports.folder_repository import FolderRepository
from files_api.application.ports.visibility import VisibilityScope
from files_api.domain.access import (
    AccessContext,
    AccessDecision,
    AccessEvaluator,
    DenialReason,
)
from files_api.domain.access_audit import AccessAuditAction, AccessAuditEvent
from files_api.domain.file import FileRecord
from files_api.domain.folder import Folder, OwnerUnit
from files_api.domain.permissions import Principal


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid4()}"


class FolderAccess:
    def __init__(
        self,
        folders: FolderRepository,
        contexts: AccessContextService,
        audit: AccessAuditLog,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self.folders = folders
        self.contexts = contexts
        self.audit = audit
        self.clock = clock

    # --- Contexto e avaliador ---

    def context(
        self,
        principal: Principal,
        correlation_id: str | None,
        *,
        for_management: bool = False,
    ) -> AccessContext:
        return self.contexts.build(principal, correlation_id, for_management=for_management)

    def evaluator(self, context: AccessContext, now: datetime) -> AccessEvaluator:
        """Avaliador com as emergencias vigentes de quem consulta.

        Com os perfis desconhecidos, as emergencias tambem sao carregadas: a negacao
        que poderia ter vindo de uma delas responde 503, e nao 403.
        """

        emergencies: tuple = ()
        if context.user_id is not None and (context.is_admin or not context.roles_known):
            emergencies = self.folders.list_active_emergencies(context.user_id, now)
        return AccessEvaluator(
            now=now,
            emergency_accesses=emergencies,
            emergency_subfolders={
                folder_id: self.folders.list_subfolder_ids(folder_id)
                for folder_id in {emergency.folder_id for emergency in emergencies}
            },
        )

    def scope(self, context: AccessContext, now: datetime) -> VisibilityScope:
        return VisibilityScope(context=context, now=now)

    # --- Pasta ---

    def folder_or_404(self, folder_id: str) -> Folder:
        folder = self.folders.get_folder(folder_id)
        if folder is None:
            raise FolderNotFoundError
        return folder

    def folder_decision(
        self, context: AccessContext, folder: Folder, evaluator: AccessEvaluator
    ) -> AccessDecision:
        return evaluator.folder(
            context, folder, self.folders.list_grants(folder_id=folder.folder_id)
        )

    def require_folder_access(
        self, context: AccessContext, folder: Folder, evaluator: AccessEvaluator
    ) -> AccessDecision:
        decision = self.folder_decision(context, folder, evaluator)
        raise_if_denied(decision)
        return decision

    def require_manager(self, context: AccessContext, owner: OwnerUnit) -> None:
        """Criar pasta e gerir o acesso: so os responsaveis da unidade dona (ADR-054,
        itens 3 e 4; `DEC-080` q2)."""

        if context.manages(owner):
            return
        if not context.managers_known:
            raise AccessSourceUnavailableError
        raise FolderAccessDeniedError(DenialReason.UNIT_MANAGER.value)

    # --- Arquivo da pasta ---

    def file_decision(
        self,
        context: AccessContext,
        folder: Folder,
        record: FileRecord,
        evaluator: AccessEvaluator,
    ) -> AccessDecision:
        return evaluator.file(
            context,
            folder,
            record,
            self.folders.list_grants(folder_id=folder.folder_id),
            self.folders.list_grants(file_id=record.file_id),
        )

    def check_file(
        self,
        principal: Principal,
        record: FileRecord,
        correlation_id: str | None,
        operation: str,
    ) -> None:
        """Leitura do arquivo de pasta (`getFile`, `getFilePreviewUrl`; ADR-054, item 9).

        O arquivo fora de pastas segue a regra da SPEC-001, sem consulta nenhuma.
        """

        if record.folder_id is None:
            return
        folder = self.folders.get_folder(record.folder_id)
        if folder is None:
            raise FolderAccessDeniedError(DenialReason.FOLDER_ACCESS.value)
        now = self.clock()
        context = self.context(principal, correlation_id)
        decision = self.file_decision(context, folder, record, self.evaluator(context, now))
        raise_if_denied(decision)
        self.record_emergency_use(principal, decision, record, operation, correlation_id, now)

    def record_emergency_use(
        self,
        principal: Principal,
        decision: AccessDecision,
        record: FileRecord,
        operation: str,
        correlation_id: str | None,
        now: datetime,
    ) -> None:
        """Cada arquivo acessado na emergencia vai para a auditoria (ADR-054, item 5)."""

        if decision.emergency is None or principal.user_id is None:
            return
        self.audit.record(
            AccessAuditEvent(
                action=AccessAuditAction.EMERGENCY_FILE_ACCESSED,
                user_id=principal.user_id,
                resource_type="file",
                resource_id=record.file_id,
                occurred_at=now,
                correlation_id=correlation_id,
                folder_id=record.folder_id,
                file_id=record.file_id,
                details={
                    "emergencyAccessId": decision.emergency.emergency_id,
                    "operation": operation,
                },
            )
        )

    def record(
        self,
        action: AccessAuditAction,
        user_id: str,
        resource_type: str,
        resource_id: str,
        now: datetime,
        correlation_id: str | None,
        *,
        folder_id: str | None = None,
        file_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.audit.record(
            AccessAuditEvent(
                action=action,
                user_id=user_id,
                resource_type=resource_type,
                resource_id=resource_id,
                occurred_at=now,
                correlation_id=correlation_id,
                folder_id=folder_id,
                file_id=file_id,
                details=details or {},
            )
        )


def raise_if_denied(decision: AccessDecision) -> None:
    if decision.allowed:
        return
    if decision.unconfirmed:
        raise AccessSourceUnavailableError
    reason = decision.reason or DenialReason.FOLDER_ACCESS
    raise FolderAccessDeniedError(reason.value)
