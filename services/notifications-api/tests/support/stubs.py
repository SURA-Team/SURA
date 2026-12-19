"""Dubles em memoria das dependencias do notifications-api (SPEC-040, T025).

Servico de Usuarios (`lookupUserDirectory`), identidade pela Auth API e relogio. Cada
duble pode ser posto fora do ar com `down = True`, que vira o mesmo erro dos clientes
reais.

Tambem ficam aqui os **dois tipos de teste** (D6 e SC-005), registrados so no catalogo
dos testes: um de `chat` fora da central, que usa `pendingCount`, e um de `tasks` dentro
dela, com o autor no push. Eles provam que um tipo novo entra so com a entrada no
catalogo, sem mudar a publicacao, o envio, a central nem as regras.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from types import MappingProxyType

from notifications_api.application.errors import DependencyUnavailableError
from notifications_api.application.ports.identity import (
    AccessTokenRejectedError,
    IdentityUnavailableError,
    PasswordChangeRequiredError,
)
from notifications_api.application.ports.user_directory import DirectoryEntry
from notifications_api.domain.catalog import (
    CATALOG,
    SCREEN_NOTIFICATION_CENTER,
    Catalog,
    CatalogEntry,
    GroupContext,
    PushContext,
    PushText,
    Target,
)

# Tipo de teste do Chat: fora da central, com a quantidade contada pelo modulo (D7).
TEST_CHAT_TYPE = "chat.testMessage"
# Tipo de teste de Tarefas: na central, com o autor no texto do push.
TEST_TASKS_TYPE = "tasks.testAssigned"


def _chat_push(context: PushContext) -> PushText:
    return PushText(context.actor_name or "Chat", "Nova mensagem.")


def _chat_grouped(context: GroupContext) -> PushText:
    return PushText(
        context.actor_name or "Chat", f"{context.count} mensagens novas."
    )


def _tasks_push(context: PushContext) -> PushText:
    author = context.actor_name or "Alguém"
    return PushText("Tarefa atribuída", f"{author} atribuiu uma tarefa a você.")


def _tasks_grouped(context: GroupContext) -> PushText:
    return PushText(f"{context.count} tarefas atribuídas", "Você recebeu tarefas novas.")


TEST_ENTRIES: tuple[CatalogEntry, ...] = (
    CatalogEntry(
        type=TEST_CHAT_TYPE,
        module="chat",
        in_center=False,
        title="Mensagem",
        summary=lambda params, actor: "Mensagem nova.",
        push=_chat_push,
        push_grouped=_chat_grouped,
        target=lambda item_id, params: Target(
            SCREEN_NOTIFICATION_CENTER, MappingProxyType({})
        ),
        optional_params=frozenset({"conversationName"}),
    ),
    CatalogEntry(
        type=TEST_TASKS_TYPE,
        module="tasks",
        in_center=True,
        title="Tarefa atribuída",
        summary=lambda params, actor: f"{actor or 'Alguém'} atribuiu: {params['taskTitle']}",
        push=_tasks_push,
        push_grouped=_tasks_grouped,
        target=lambda item_id, params: Target(
            SCREEN_NOTIFICATION_CENTER, MappingProxyType({})
        ),
        required_params=frozenset({"taskTitle"}),
    ),
)

TEST_CATALOG: Catalog = CATALOG.with_entries(*TEST_ENTRIES)


@dataclass
class FakeUsers:
    """Servico de Usuarios em memoria."""

    entries: dict[str, DirectoryEntry] = field(default_factory=dict)
    down: bool = False
    lookups: list[list[str]] = field(default_factory=list)

    def put(self, user_id: str, status: str = "active", *, name: str | None = None) -> None:
        self.entries[user_id] = DirectoryEntry(
            id=user_id, status=status, name=name or f"Nome {user_id}"
        )

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        self.lookups.append(list(ids))
        if self.down:
            raise DependencyUnavailableError("users-api")
        return [self.entries[i] for i in dict.fromkeys(ids) if i in self.entries]


@dataclass
class FakeIdentity:
    """Auth API em memoria: o access token de teste e o proprio usuario.

    `recusado` faz a Auth API recusar o token; `senha-temporaria`, pedir a troca de senha;
    `down = True` simula a Auth API fora do ar.
    """

    down: bool = False
    calls: list[str] = field(default_factory=list)

    def authenticate(self, access_token: str, correlation_id: str | None) -> str:
        self.calls.append(access_token)
        if self.down:
            raise IdentityUnavailableError
        if access_token == "recusado":
            raise AccessTokenRejectedError
        if access_token == "senha-temporaria":
            raise PasswordChangeRequiredError
        return access_token


@dataclass
class FixedClock:
    """Relogio parado, que os testes avancam com `advance`."""

    now: datetime = field(default_factory=lambda: datetime(2026, 12, 14, 12, 0, tzinfo=UTC))

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta: float) -> None:
        self.now = self.now + timedelta(**delta)


def user_token(user_id: str) -> Mapping[str, str]:
    """Cabecalho `Authorization` de teste para as operacoes publicas."""

    return {"Authorization": f"Bearer {user_id}"}
