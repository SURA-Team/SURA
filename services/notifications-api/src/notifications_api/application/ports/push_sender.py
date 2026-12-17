"""Porta do emissor de push (D8): FCM no Android, APNs no iPhone ou o simulado.

A mensagem ja vem montada pelo despacho, com o conteudo minimo do catalogo (D6) e o
agrupamento de D7. O emissor so entrega e informa o resultado; o token recusado pelo
fornecedor faz o despacho apagar o registro do aparelho (ADR-060, item 5).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol


class PushOutcome(StrEnum):
    """Resultado da entrega de um push a um aparelho."""

    SENT = "sent"
    # O fornecedor recusou o token (`UNREGISTERED`, 410 ou `BadDeviceToken`).
    TOKEN_REJECTED = "token_rejected"
    # Falha temporaria depois das repeticoes, ou plataforma sem credencial: o push se perde
    # e o aviso continua na central (D4).
    FAILED = "failed"
    DISABLED = "disabled"


@dataclass(frozen=True, slots=True)
class PushDevice:
    """Aparelho de destino; o token nunca vai a log completo."""

    id: str
    platform: str
    push_token: str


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


class PushSender(Protocol):
    def send(self, device: PushDevice, message: PushMessage) -> PushOutcome: ...
