"""App do chat-api para os testes de contrato e de integracao com o banco.

O banco e o PostgreSQL de `CHAT_TEST_POSTGRES_URL`. A Auth API, o Servico de Usuarios,
Estrutura Organizacional e Arquivos sao dubles em memoria. O access token de teste tem a
forma `user-1` ou `user-1|chat.generalChannel.publish,chat.channels.manage`: o usuario e
as permissoes que a Auth API devolveria.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

from chat_api.api.dependencies import (
    get_audit_trail,
    get_permission_resolver,
    get_profile_resolver,
    get_session_factory,
    get_user_directory,
)
from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.ports.directory import (
    DirectoryEntry,
    DirectoryPage,
    StructureRef,
)
from chat_api.application.ports.permission_resolver import AccessTokenRejectedError
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.domain.permissions import GrantedPermission, Principal
from chat_api.infrastructure.audit import InMemoryAuditTrail
from chat_api.infrastructure.database import create_session_factory
from chat_api.main import create_app


def token(user_id: str, *permissions: str) -> dict[str, str]:
    value = user_id if not permissions else f"{user_id}|{','.join(permissions)}"
    return {"Authorization": f"Bearer {value}"}


class FakePermissionResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        if access_token == "recusado":
            raise AccessTokenRejectedError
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

    def put(
        self,
        user_id: str,
        status: str = "active",
        property_id: str | None = None,
        *,
        name: str | None = None,
        photo_file_id: str | None = None,
    ) -> None:
        self.entries[user_id] = DirectoryEntry(
            id=user_id,
            status=status,
            name=name or f"Nome {user_id}",
            photo_file_id=photo_file_id,
            property_id=property_id,
            job_title_id="job-1" if property_id else None,
        )

    def list_active(
        self, *, search: str | None, page: int, page_size: int, correlation_id: str | None
    ) -> DirectoryPage:
        if self.down:
            raise DependencyUnavailableError("users-api")
        self.page_size_seen.append(page_size)
        active = sorted(
            (
                e
                for e in self.entries.values()
                if e.status == "active" and (search is None or _fold(search) in _fold(e.name))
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

    def put_property(self, property_id: str, status: str = "active") -> None:
        self.properties[property_id] = StructureRef(property_id, f"Hotel {property_id}", status)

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
class ChatTestApp:
    client: TestClient
    users: FakeUsers
    structure: FakeStructure
    audit: InMemoryAuditTrail
    session_factory: sessionmaker


def build_chat_app(engine: Engine) -> ChatTestApp:
    users = FakeUsers()
    structure = FakeStructure()
    audit = InMemoryAuditTrail()
    session_factory = create_session_factory(engine)
    # Sem cache entre requisicoes nos testes: cada consulta ve o estado atual dos dubles.
    app = create_app()
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    app.dependency_overrides[get_permission_resolver] = FakePermissionResolver
    app.dependency_overrides[get_user_directory] = lambda: users
    app.dependency_overrides[get_profile_resolver] = lambda: ProfileResolver(
        users=users, structure=structure, files=FakeFiles()
    )
    app.dependency_overrides[get_audit_trail] = lambda: audit
    return ChatTestApp(
        client=TestClient(app),
        users=users,
        structure=structure,
        audit=audit,
        session_factory=session_factory,
    )
