"""App do chat-api para os testes de contrato e de integracao com o banco.

O banco e o PostgreSQL de `CHAT_TEST_POSTGRES_URL`. A Auth API, o Servico de Usuarios,
Estrutura Organizacional e Arquivos sao dubles em memoria. O access token de teste tem a
forma `user-1` ou `user-1|chat.generalChannel.publish,chat.channels.manage`: o usuario e
as permissoes que a Auth API devolveria. O pedido do ticket da conexao em tempo real
(SPEC-024) le `sessionId` e `exp` do token: para ele, `jwt_token` monta um token no
formato JWT, sem assinatura, com as mesmas permissoes na claim `permissions`.

O Servico de Notificacoes (SPEC-028) e o duble `FakeNotificationPublishing`: guarda os
eventos publicados e responde `accepted`, ou falha com `down = True`.

`build_chat_app(engine, realtime=True)` liga tambem o tempo real da instancia (registro,
escuta `LISTEN` e verificacao de prazo), que so sobe com o cliente usado como gerenciador
de contexto (`with app.client:`), como o `lifespan` do servidor.
"""

from __future__ import annotations

import asyncio
import base64
import dataclasses
import json
import sys
import time
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker
from sura_common.notifications import (
    EventPublishResult,
    NotificationEvent,
    PublishOutcome,
)

from chat_api.api.dependencies import (
    get_attachment_files,
    get_attachment_service,
    get_audit_trail,
    get_chat_settings,
    get_notification_publishing,
    get_permission_resolver,
    get_profile_resolver,
    get_session_factory,
    get_tasks_client,
    get_user_directory,
)
from chat_api.api.realtime_runtime import RealtimeRuntime, build_realtime_runtime
from chat_api.application.attachment_service import AttachmentService
from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.ports.directory import (
    DirectoryEntry,
    DirectoryPage,
    StructureRef,
)
from chat_api.application.ports.file_links import ReadUrlResult
from chat_api.application.ports.permission_resolver import AccessTokenRejectedError
from chat_api.application.ports.tasks_client import TaskSummary
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.domain.attachment import FileStatus, FileSummary, ReadUrlOutcome
from chat_api.domain.permissions import GrantedPermission, Principal
from chat_api.infrastructure.audit import InMemoryAuditTrail
from chat_api.infrastructure.database import create_session_factory
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from chat_api.main import create_app
from chat_api.settings import load_chat_settings

REALTIME_PUBLIC_URL = "ws://testserver/api/v1/chat/realtime"


def token(user_id: str, *permissions: str) -> dict[str, str]:
    value = user_id if not permissions else f"{user_id}|{','.join(permissions)}"
    return {"Authorization": f"Bearer {value}"}


def jwt_token(
    user_id: str,
    *permissions: str,
    session_id: str = "sessao-1",
    expires_in_seconds: int = 900,
) -> str:
    """Token no formato JWT, sem assinatura: o duble da Auth API so le as claims."""

    def part(data: dict[str, object]) -> str:
        raw = json.dumps(data, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")

    claims = {
        "sub": user_id,
        "sessionId": session_id,
        "exp": int(time.time()) + expires_in_seconds,
        "permissions": list(permissions),
    }
    return f"{part({'alg': 'none', 'typ': 'JWT'})}.{part(claims)}.assinatura"


def jwt_headers(user_id: str, *permissions: str, **kwargs: object) -> dict[str, str]:
    return {"Authorization": f"Bearer {jwt_token(user_id, *permissions, **kwargs)}"}  # type: ignore[arg-type]


class FakePermissionResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        if access_token == "recusado":
            raise AccessTokenRejectedError
        # O JWT comeca pelo cabecalho em base64 (`{"` vira `eyJ`); o token simples pode ter
        # pontos nas permissoes, como `chat.generalChannel.publish`.
        if access_token.startswith("eyJ") and access_token.count(".") == 2:
            payload = access_token.split(".")[1]
            claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
            return Principal(
                user_id=claims["sub"],
                permissions=tuple(GrantedPermission(c) for c in claims.get("permissions", [])),
            )
        user_id, _, raw = access_token.partition("|")
        permissions = tuple(GrantedPermission(code) for code in raw.split(",") if code)
        return Principal(user_id=user_id, permissions=permissions)


@dataclass
class FakeUsers:
    """Servico de Usuarios em memoria: `listUserDirectory` e `lookupUserDirectory`."""

    entries: dict[str, DirectoryEntry] = field(default_factory=dict)
    down: bool = False
    lookups: list[list[str]] = field(default_factory=list)
    page_size_seen: list[int] = field(default_factory=list)
    excluded_seen: list[str | None] = field(default_factory=list)

    def put(
        self,
        user_id: str,
        status: str = "active",
        property_id: str | None = None,
        *,
        name: str | None = None,
        photo_file_id: str | None = None,
        chat_permissions: Sequence[str] = (),
    ) -> None:
        self.entries[user_id] = DirectoryEntry(
            id=user_id,
            status=status,
            name=name or f"Nome {user_id}",
            photo_file_id=photo_file_id,
            property_id=property_id,
            job_title_id="job-1" if property_id else None,
            # `chatPermissions` do diretorio (SPEC-023).
            chat_permissions=tuple(chat_permissions),
        )

    def list_active(
        self,
        *,
        search: str | None,
        page: int,
        page_size: int,
        correlation_id: str | None,
        exclude_chat_permission: str | None = None,
    ) -> DirectoryPage:
        if self.down:
            raise DependencyUnavailableError("users-api")
        self.page_size_seen.append(page_size)
        self.excluded_seen.append(exclude_chat_permission)
        active = sorted(
            (
                e
                for e in self.entries.values()
                if e.status == "active"
                and (search is None or _fold(search) in _fold(e.name))
                # `excludeChatPermission` antes da paginacao (SPEC-023).
                and (exclude_chat_permission not in e.chat_permissions)
            ),
            key=lambda e: (_fold(e.name), e.id),
        )
        total_pages = max(1, -(-len(active) // page_size)) if active else 0
        page = min(page, total_pages) if total_pages else 1
        start = (page - 1) * page_size
        return DirectoryPage(
            items=tuple(active[start : start + page_size]),
            page=page,
            page_size=page_size,
            total_items=len(active),
            total_pages=total_pages,
        )

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        self.lookups.append(list(ids))
        if self.down:
            raise DependencyUnavailableError("users-api")
        return [self.entries[i] for i in dict.fromkeys(ids) if i in self.entries]


@dataclass
class FakeStructure:
    properties: dict[str, StructureRef] = field(default_factory=dict)
    down: bool = False

    def put_property(
        self, property_id: str, status: str = "active", property_type: str = "hotel"
    ) -> None:
        # `type` de `PropertyLookupItem`, para o filtro de Solicitacoes (SPEC-023).
        self.properties[property_id] = StructureRef(
            property_id, f"Hotel {property_id}", status, type=property_type
        )

    def lookup_properties(
        self, ids: Sequence[str], correlation_id: str | None
    ) -> list[StructureRef]:
        if self.down:
            raise DependencyUnavailableError("org-api")
        return [self.properties[i] for i in ids if i in self.properties]

    def lookup_job_titles(
        self, ids: Sequence[str], correlation_id: str | None
    ) -> list[StructureRef]:
        if self.down:
            raise DependencyUnavailableError("org-api")
        return [StructureRef(i, f"Cargo {i}", "active") for i in ids]


class FakeFiles:
    def issue_read_url(
        self, file_id: str, access_token: str | None, correlation_id: str | None
    ) -> str | None:
        return f"https://arquivos.local/{file_id}?assinatura=x"


def _fold(value: str | None) -> str:
    """Sem acento e sem diferenca de maiusculas, como a busca do Servico de Usuarios."""

    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(c for c in normalized if not unicodedata.combining(c)).casefold()


@dataclass
class FakeNotificationPublishing:
    """`publishNotifications` em memoria (SPEC-028): `down` simula a falha de rede."""

    published: list[NotificationEvent] = field(default_factory=list)
    calls: int = 0
    down: bool = False

    def publish(
        self, events: Sequence[NotificationEvent], correlation_id: str | None = None
    ) -> list[EventPublishResult]:
        self.calls += 1
        if self.down:
            return [
                EventPublishResult(e.event_key, PublishOutcome.RETRY, "network_error")
                for e in events
            ]
        self.published.extend(events)
        return [EventPublishResult(e.event_key, PublishOutcome.ACCEPTED) for e in events]


class FakeTasks:
    """`getTaskSummary` do Gerenciamento de Tarefas (SPEC-030, T068), pelo contrato: o
    resumo gravado em `put`, `None` (404) para o resto e indisponivel com `down`."""

    def __init__(self) -> None:
        self.summaries: dict[str, TaskSummary] = {}
        self.down = False
        self.calls = 0

    def put(self, summary: TaskSummary) -> None:
        self.summaries[summary.id] = summary

    def get_task_summary(self, task_id: str, correlation_id: str | None) -> TaskSummary | None:
        del correlation_id
        self.calls += 1
        if self.down:
            raise DependencyUnavailableError("tasks-api")
        return self.summaries.get(task_id)


class FakeChatFiles:
    """O Servico de Arquivos dos anexos (SPEC-029) pelo contrato: `getFileSummary`,
    `linkFile`, `unlinkFile` e `issueFileReadUrl`. `put` grava um arquivo; `outcomes`
    diz o que `issueFileReadUrl` responde (liberado por padrao); `down` torna tudo
    indisponivel e `unlink_down` so o desvinculo."""

    def __init__(self) -> None:
        self.summaries: dict[str, FileSummary] = {}
        self.outcomes: dict[str, ReadUrlOutcome] = {}
        self.links: set[tuple[str, str]] = set()
        self.linked: list[tuple[str, str, str]] = []
        self.unlinked: list[tuple[str, str]] = []
        self.read_calls: list[str] = []
        self.tokens: list[str | None] = []
        self.down = False
        self.unlink_down = False

    def put(
        self,
        file_id: str,
        *,
        content_type: str = "image/jpeg",
        size_bytes: int = 1000,
        uploaded_by_id: str = "dono",
        status: FileStatus = FileStatus.RELEASED,
        purpose: str = "chatAttachment",
        name: str | None = None,
    ) -> str:
        self.summaries[file_id] = FileSummary(
            id=file_id,
            purpose=purpose,
            content_type=content_type,
            size_bytes=size_bytes,
            status=status,
            uploaded_by_id=uploaded_by_id,
            name=name,
        )
        if status is FileStatus.QUARANTINED:
            self.outcomes[file_id] = ReadUrlOutcome.QUARANTINED
        else:
            self.outcomes.pop(file_id, None)
        return file_id

    def get_summary(
        self, file_id: str, correlation_id: str | None, *, access_token: str | None = None
    ) -> FileSummary | None:
        del correlation_id
        self.tokens.append(access_token)
        if self.down:
            raise DependencyUnavailableError("files-api")
        return self.summaries.get(file_id)

    def read_url(
        self, file_id: str, correlation_id: str | None, *, access_token: str | None = None
    ) -> ReadUrlResult:
        del correlation_id, access_token
        if self.down:
            raise DependencyUnavailableError("files-api")
        self.read_calls.append(file_id)
        if file_id not in self.summaries:
            return ReadUrlResult(ReadUrlOutcome.NOT_FOUND)
        outcome = self.outcomes.get(file_id, ReadUrlOutcome.RELEASED)
        if outcome is not ReadUrlOutcome.RELEASED:
            return ReadUrlResult(outcome)
        return ReadUrlResult(
            ReadUrlOutcome.RELEASED,
            url=f"https://arquivos.test/{file_id}?assinatura=x",
            expires_at=datetime.now(UTC) + timedelta(minutes=15),
        )

    def link(
        self,
        file_id: str,
        message_id: str,
        author_user_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> bool:
        del correlation_id, access_token
        if self.down:
            raise DependencyUnavailableError("files-api")
        summary = self.summaries.get(file_id)
        if summary is None or summary.uploaded_by_id != author_user_id:
            return False
        self.links.add((file_id, message_id))
        self.linked.append((file_id, message_id, author_user_id))
        return True

    def unlink(
        self,
        file_id: str,
        message_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> None:
        del correlation_id, access_token
        if self.down or self.unlink_down:
            raise DependencyUnavailableError("files-api")
        self.links.discard((file_id, message_id))
        self.unlinked.append((file_id, message_id))


@dataclass
class ChatTestApp:
    client: TestClient
    users: FakeUsers
    structure: FakeStructure
    audit: InMemoryAuditTrail
    session_factory: sessionmaker
    notifications: FakeNotificationPublishing = field(default_factory=FakeNotificationPublishing)
    tasks: FakeTasks = field(default_factory=FakeTasks)
    files: FakeChatFiles = field(default_factory=FakeChatFiles)

    @property
    def realtime(self) -> RealtimeRuntime:
        """O tempo real da instancia; so existe dentro de `with app.client:`."""

        runtime = self.client.app.state.realtime  # type: ignore[attr-defined]
        assert runtime is not None, "use o cliente com `with app.client:`"
        return runtime

    def run(self, coroutine_factory):  # type: ignore[no-untyped-def]
        """Roda uma corrotina no laco de eventos da instancia (o do cliente de teste)."""

        portal = self.client.portal  # type: ignore[attr-defined]
        assert portal is not None, "use o cliente com `with app.client:`"
        return portal.call(coroutine_factory)


def _backend_options() -> dict[str, object]:
    # O psycopg assincrono da escuta `LISTEN` so aceita o laco com seletor no Windows.
    if sys.platform == "win32":
        return {"loop_factory": asyncio.SelectorEventLoop}
    return {}


def build_chat_app(
    engine: Engine,
    *,
    realtime: bool = False,
    database_url: str | None = None,
    users: FakeUsers | None = None,
    structure: FakeStructure | None = None,
    settings_overrides: Mapping[str, Any] | None = None,
) -> ChatTestApp:
    """App de teste. Com `realtime`, liga o tempo real da instancia ao banco de teste.

    Duas instancias podem dividir os mesmos dubles (`users`, `structure`), como duas
    copias do chat-api atras do balanceador.
    """

    users = users or FakeUsers()
    structure = structure or FakeStructure()
    audit = InMemoryAuditTrail()
    session_factory = create_session_factory(engine)
    settings = dataclasses.replace(
        load_chat_settings(),
        database_url=database_url or "",
        realtime_public_url=REALTIME_PUBLIC_URL,
        # SPEC-027: os testes de presenca encurtam ou alongam os tempos.
        **dict(settings_overrides or {}),
    )

    def realtime_runtime() -> RealtimeRuntime | None:
        if not realtime:
            return None
        assert database_url, "o tempo real precisa de `database_url`"
        profiles = ProfileResolver(users=users, structure=structure, files=FakeFiles())
        return build_realtime_runtime(
            settings, session_factory, profiles, database_url=database_url
        )

    # Sem cache entre requisicoes nos testes: cada consulta ve o estado atual dos dubles.
    app = create_app(realtime_runtime)
    app.dependency_overrides[get_chat_settings] = lambda: settings
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    app.dependency_overrides[get_permission_resolver] = FakePermissionResolver
    app.dependency_overrides[get_user_directory] = lambda: users
    app.dependency_overrides[get_profile_resolver] = lambda: ProfileResolver(
        users=users, structure=structure, files=FakeFiles()
    )
    app.dependency_overrides[get_audit_trail] = lambda: audit
    notifications = FakeNotificationPublishing()
    app.dependency_overrides[get_notification_publishing] = lambda: notifications
    tasks = FakeTasks()
    app.dependency_overrides[get_tasks_client] = lambda: tasks
    # SPEC-029: o Servico de Arquivos dos anexos, sem o limite de consultas na leitura.
    files = FakeChatFiles()
    app.dependency_overrides[get_attachment_files] = lambda: files
    app.dependency_overrides[get_attachment_service] = lambda: AttachmentService(
        PostgresUnitOfWork(session_factory), files, recheck_seconds=0
    )
    return ChatTestApp(
        client=TestClient(app, backend_options=_backend_options()),
        users=users,
        structure=structure,
        audit=audit,
        session_factory=session_factory,
        notifications=notifications,
        tasks=tasks,
        files=files,
    )
