"""Presenca no Chat (SPEC-027; ADR-050; pesquisa R2 a R5; data-model.md).

Cada conexao em tempo real aberta vira uma linha na tabela `UNLOGGED` de presenca:

- `connection_opened`: grava a linha aberta e, se o colaborador passou a online, envia o
  aviso `presence` na mesma transacao (R3, R4);
- `connection_closed`: poe a linha em carencia, sem aviso; a varredura decide depois se
  ele ficou ausente (FR-006). Idempotente;
- `heartbeat`: regrava as linhas das conexoes abertas desta instancia (R2, D5);
- `sweep`: apaga as linhas vencidas e avisa quem ficou sem nenhuma (R4);
- `shutdown`: desligamento ordenado, poe as linhas da instancia em carencia (R3);
- `subscribe`: troca a assinatura da conexao e envia o estado inicial (R5);
- `on_notice`: rele o estado do colega e entrega so a quem o assina, quando o estado
  visivel para aquela conexao mudou (D6).

O filtro do perfil restrito e do servidor e falha fechado (ADR-050, item 2; FR-005a): a
marcacao do colega que nao pode ser conferida da `hidden`, e a permissao de quem recebe
e a do ticket da conexao (ADR-062, item 2).
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from chat_api.application.ports.presence import (
    PresenceFacts,
    PresenceLog,
    PresenceRegistry,
    RestrictedProfileLookup,
)
from chat_api.application.ports.realtime import RealtimeConnection
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.domain.member import MemberStatus
from chat_api.domain.presence import PresenceStatus, visible_status

SWEEP_BATCH = 1000

PresenceEventBuilder = Callable[[Mapping[str, str]], dict[str, Any]]


class PresenceService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        registry: PresenceRegistry,
        restricted: RestrictedProfileLookup,
        event: PresenceEventBuilder,
        log: PresenceLog,
        *,
        ttl_seconds: float,
        grace_seconds: float,
        instance_id: str | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._registry = registry
        self._restricted = restricted
        self._event = event
        self._log = log
        self._ttl = ttl_seconds
        self._grace = grace_seconds
        self.instance_id = instance_id or str(uuid.uuid4())

    # Ciclo de vida das linhas (chamadas sincronas, fora do laco de eventos).

    def connection_opened(self, connection: RealtimeConnection) -> None:
        with self._unit_of_work() as repos:
            had_other = repos.presence.open(
                connection.connection_id,
                connection.user_id,
                self.instance_id,
                self._ttl,
            )
            if not had_other:
                repos.notifier.notify_presence(
                    connection.user_id, connection.correlation_id
                )

    def connection_closed(self, connection: RealtimeConnection) -> None:
        with self._unit_of_work() as repos:
            repos.presence.start_grace(
                connection.connection_id, connection.user_id, self.instance_id, self._grace
            )

    def heartbeat(self) -> None:
        connections = [
            (c.connection_id, c.user_id) for c in self._registry.all_connections()
        ]
        with self._unit_of_work() as repos:
            repos.presence.refresh_open(connections, self.instance_id, self._ttl)

    def sweep(self) -> int:
        """Apaga as linhas vencidas, em lotes; devolve quantos ficaram ausentes."""

        total = 0
        while True:
            with self._unit_of_work() as repos:
                users = repos.presence.sweep(SWEEP_BATCH)
                for user_id in users:
                    repos.notifier.notify_presence(user_id, None)
            total += len(users)
            if len(users) < SWEEP_BATCH:
                break
        if total:
            self._log.presence_swept(removed_users=total)
        return total

    def shutdown(self) -> None:
        with self._unit_of_work() as repos:
            repos.presence.start_grace_for_instance(self.instance_id, self._grace)

    # Assinatura e entrega (no laco de eventos; o banco vai para outra thread).

    async def subscribe(
        self, connection: RealtimeConnection, user_ids: Sequence[str]
    ) -> None:
        self._registry.subscribe_presence(connection, user_ids)
        self._log.presence_subscribed(
            correlation_id=connection.correlation_id, users=len(user_ids)
        )
        if not user_ids:
            return
        statuses = await asyncio.to_thread(
            self._visible_for,
            user_ids,
            {connection.can_contact_restricted},
            connection.correlation_id,
        )
        current = statuses[connection.can_contact_restricted]
        connection.presence_sent = {u: current[u].value for u in user_ids}
        await self._registry.deliver(
            [(connection, self._event(connection.presence_sent))]
        )

    async def on_notice(self, payload: Mapping[str, Any]) -> None:
        user_id = payload.get("userId")
        if not isinstance(user_id, str) or not self._registry.has_presence_subscribers(
            user_id
        ):
            return
        correlation_id = payload.get("correlationId")
        correlation_id = correlation_id if isinstance(correlation_id, str) else None
        subscribers = self._registry.presence_subscribers(user_id)
        permissions = {c.can_contact_restricted for c in subscribers}
        statuses = await asyncio.to_thread(
            self._visible_for, [user_id], permissions, correlation_id
        )
        deliveries = []
        for connection in subscribers:
            status = statuses[connection.can_contact_restricted][user_id].value
            if connection.presence_sent.get(user_id) == status:
                continue
            connection.presence_sent[user_id] = status
            deliveries.append((connection, self._event({user_id: status})))
        if not deliveries:
            return
        result = await self._registry.deliver(deliveries)
        self._log.presence_delivered(
            correlation_id=correlation_id,
            connections=result.delivered,
            failures=result.failed,
        )

    def _visible_for(
        self,
        user_ids: Sequence[str],
        permissions: set[bool],
        correlation_id: str | None,
    ) -> dict[bool, dict[str, PresenceStatus]]:
        """O estado de cada colega para cada valor da permissao de quem recebe."""

        with self._unit_of_work() as repos:
            facts = repos.presence.facts(user_ids)
        active = [
            user_id
            for user_id, fact in facts.items()
            if fact.member_status is MemberStatus.ACTIVE
        ]
        restricted = self._restricted_flags(active, correlation_id)
        return {
            permission: {
                user_id: visible_status(
                    member_status=facts.get(user_id, _UNKNOWN).member_status,
                    has_valid_connection=facts.get(
                        user_id, _UNKNOWN
                    ).has_valid_connection,
                    restricted=restricted.get(user_id),
                    viewer_can_contact_restricted=permission,
                )
                for user_id in user_ids
            }
            for permission in permissions
        }

    def _restricted_flags(
        self, user_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, bool]:
        if not user_ids:
            return {}
        try:
            return self._restricted.restricted(user_ids, correlation_id)
        except Exception as exc:  # noqa: BLE001 - sem conferir, sem indicador (falha fechada)
            self._log.presence_failure(
                step="restrictedLookup", error_type=type(exc).__name__
            )
            return {}


_UNKNOWN = PresenceFacts(member_status=None, has_valid_connection=False)
