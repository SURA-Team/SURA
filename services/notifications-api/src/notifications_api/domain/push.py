"""Mensagem de push e resultado do envio (SPEC-040, T043; D7 e data-model.md).

A mensagem leva so o que o catalogo montou: titulo e texto do push, a chave do cartao, o
som e os dados do toque, que sao identificadores (`notificationId`, `type`, `module`,
`itemId`, `screen` e os parametros do destino). Nenhum valor de `params` entra nos dados
(FR-007, "Conteudo do push" do data-model.md).
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum

from notifications_api.domain.catalog import (
    SOUND_ALWAYS,
    CatalogEntry,
    GroupContext,
    PushText,
    Target,
)

PLATFORM_ANDROID = "android"
PLATFORM_IOS = "ios"
PLATFORMS = (PLATFORM_ANDROID, PLATFORM_IOS)


class PushOutcome(StrEnum):
    """Resultado da entrega de um push a um aparelho."""

    SENT = "sent"
    # O fornecedor recusou o token (`UNREGISTERED`, 410 ou `BadDeviceToken`).
    TOKEN_REJECTED = "token_rejected"
    # Falha temporaria depois das repeticoes: o push se perde e o aviso continua na
    # central (D4).
    FAILED = "failed"
    # Plataforma sem credencial fora de `local` e `test` (D8).
    DISABLED = "disabled"


@dataclass(frozen=True, slots=True)
class PushDevice:
    """Aparelho de destino; o token nunca vai a log completo."""

    id: str
    platform: str
    push_token: str
    # SHA-256 do token: o log usa so o comeco dele (`token_ref`).
    push_token_hash: str = ""

    @property
    def token_ref(self) -> str:
        """Resumo do token para os logs: os 12 primeiros caracteres do SHA-256."""

        digest = self.push_token_hash or hashlib.sha256(self.push_token.encode()).hexdigest()
        return digest[:12]


@dataclass(frozen=True, slots=True)
class PushMessage:
    """Um push: textos, cartao do grupo, som e dados do toque (data-model.md)."""

    title: str
    body: str
    # Chave do cartao: `tag` no Android; `apns-collapse-id` e `thread-id` no iPhone (D7).
    card_key: str
    with_sound: bool
    # `notificationId`, `type`, `module`, `itemId`, `screen` e os parametros do destino.
    data: Mapping[str, str] = field(default_factory=dict)

    @property
    def type(self) -> str:
        return self.data.get("type", "")


@dataclass(frozen=True, slots=True)
class GroupState:
    """O grupo de um destinatario no momento do push (D7).

    `count` e a quantidade que o cartao mostra; `count_by_type`, a divisao por tipo (o
    envio de arquivos junta liberados e recusados); `new` e quantos avisos deste push sao
    novos. Quando todos sao novos, o push e o primeiro do grupo e toca o som.
    """

    count: int
    count_by_type: Mapping[str, int]
    new: int
    distinct_items: int = 1

    @property
    def is_first(self) -> bool:
        return self.count <= self.new


def build_push_message(
    *,
    entry: CatalogEntry,
    params: Mapping[str, str],
    actor_name: str | None,
    item_id: str,
    target: Target,
    grouped_target: Target,
    group: GroupState,
    card_key: str,
    notification_id: str | None,
) -> PushMessage:
    """Monta o push de um grupo, com o conteudo minimo do catalogo (D6 e D7).

    Um aviso so: o texto do tipo, o destino do item e o `notificationId` quando o aviso
    entra na central. Mais de um: o texto agrupado com a quantidade; o destino e o item
    continuam os do aviso quando o grupo e de um item so, e viram o destino do push
    agrupado (D19-B) quando sao itens diferentes, sem `itemId`.
    """

    if group.count <= 1:
        text = entry.render_push(params, actor_name)
    else:
        # SPEC-028, D8: o texto agrupado le os mesmos `params` do push de um aviso so.
        text = entry.push_grouped(
            GroupContext(
                group.count, group.count_by_type, actor_name, entry.push_view(params)
            )
        )

    single_item = group.distinct_items <= 1
    data: dict[str, str] = {"type": entry.type, "module": entry.module}
    if group.count <= 1 and notification_id is not None:
        data["notificationId"] = notification_id
    if single_item:
        data["itemId"] = item_id
        chosen = target
    else:
        chosen = grouped_target
    data["screen"] = chosen.screen
    for name, value in chosen.params.items():
        data[name] = value

    return PushMessage(
        title=text.title,
        body=text.body,
        card_key=card_key,
        with_sound=entry.sound == SOUND_ALWAYS or group.is_first,
        data=data,
    )


__all__ = [
    "PLATFORMS",
    "PLATFORM_ANDROID",
    "PLATFORM_IOS",
    "GroupState",
    "PushDevice",
    "PushMessage",
    "PushOutcome",
    "PushText",
    "build_push_message",
]
