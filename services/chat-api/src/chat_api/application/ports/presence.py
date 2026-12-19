"""Portas da presenca no Chat (SPEC-027, data-model.md e pesquisa R1 a R4).

- `PresenceRepository`: a tabela `UNLOGGED` `chat_presence_connections`, uma linha por
  conexao aberta ou em carencia, e a leitura da presenca com `chat_members`.
- `RestrictedProfileLookup`: a marcacao de perfil restrito dos colegas (ADR-045, item 6).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from chat_api.application.ports.realtime import DeliveryResult, RealtimeConnection
from chat_api.domain.member import MemberStatus


@dataclass(frozen=True, slots=True)
class PresenceFacts:
    """O que o banco diz de um colega: situacao em `chat_members` e se ha linha valida."""

    member_status: MemberStatus | None
    has_valid_connection: bool


class PresenceRepository(Protocol):
    """Linhas de presenca na sessao recebida; o aviso vai na mesma transacao."""

    def open(
        self, connection_id: str, user_id: str, instance_id: str, ttl_seconds: float
    ) -> bool:
        """Grava a linha aberta; devolve se o colaborador ja tinha outra linha valida."""
        ...

    def refresh_open(
        self,
        connections: Sequence[tuple[str, str]],
        instance_id: str,
        ttl_seconds: float,
    ) -> None:
        """Regrava abertas as conexoes `(connection_id, user_id)` da instancia
        (`INSERT ... ON CONFLICT`), o que refaz a tabela depois de esvaziada (D5)."""
        ...

    def start_grace(
        self, connection_id: str, user_id: str, instance_id: str, grace_seconds: float
    ) -> None:
        """Poe a linha em carencia, sem renovacao; idempotente. Sem linha (apagada pela
        inativacao ou pela varredura), grava-a ja fechada: o batimento que leu a conexao
        antes do fechamento nao a reabre (R3)."""
        ...

    def start_grace_for_instance(self, instance_id: str, grace_seconds: float) -> None:
        """Desligamento ordenado: todas as linhas abertas da instancia vao a carencia."""
        ...

    def delete_user(self, user_id: str) -> None:
        """Inativacao: apaga as linhas do colaborador, sem carencia."""
        ...

    def sweep(self, limit: int) -> list[str]:
        """Apaga ate `limit` linhas vencidas e devolve quem ficou sem linha valida."""
        ...

    def facts(self, user_ids: Sequence[str]) -> dict[str, PresenceFacts]:
        """Situacao e linha valida de cada colega, numa leitura."""
        ...


class RestrictedProfileLookup(Protocol):
    """Se cada colega tem `chat.restrictedProfile.apply`.

    O colega ausente do resultado nao pode ser conferido e fica sem indicador.
    """

    def restricted(
        self, user_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, bool]: ...


class PresenceRegistry(Protocol):
    """O que a presenca usa do registro de conexoes da instancia."""

    def all_connections(self) -> list[RealtimeConnection]: ...

    def subscribe_presence(
        self, connection: RealtimeConnection, user_ids: Sequence[str]
    ) -> None: ...

    def presence_subscribers(self, user_id: str) -> list[RealtimeConnection]: ...

    def has_presence_subscribers(self, user_id: str) -> bool: ...

    async def deliver(
        self, deliveries: Sequence[tuple[RealtimeConnection, dict[str, Any]]]
    ) -> DeliveryResult: ...


class PresenceLog(Protocol):
    """Log da presenca: so quantidades e a correlacao (pesquisa R9)."""

    def presence_subscribed(
        self, *, correlation_id: str | None, users: int
    ) -> None: ...

    def presence_delivered(
        self, *, correlation_id: str | None, connections: int, failures: int
    ) -> None: ...

    def presence_swept(self, *, removed_users: int) -> None: ...

    def presence_failure(self, *, step: str, error_type: str) -> None: ...
