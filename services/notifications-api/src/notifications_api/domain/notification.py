"""Aviso, grupo e chave do cartao (SPEC-040, T043; D7 e data-model.md).

O grupo e destinatario, modulo e `groupKey`. Sem `groupKey`, a chave e o tipo com o item.
O cartao do grupo no celular usa uma chave so: `tag` no Android; `apns-collapse-id` e
`thread-id` no iPhone, que aceitam ate 64 bytes. Por isso a chave do cartao e o SHA-256
do modulo com a chave do grupo, em hexadecimal: 64 caracteres ASCII, sem dado do item.
"""

from __future__ import annotations

import hashlib

# Limite do `apns-collapse-id` no APNs (D7).
CARD_KEY_MAX_BYTES = 64


def group_key_for(notification_type: str, item_id: str, group_key: str | None) -> str:
    """Chave do grupo do aviso: o `groupKey` recebido ou, sem ele, o tipo com o item."""

    return group_key if group_key else f"{notification_type}:{item_id}"


def card_key_for(module: str, group_key: str) -> str:
    """Chave do cartao do grupo no celular, com 64 bytes (D7).

    O destinatario nao entra: o cartao ja e do aparelho dele. O resumo nao revela o item
    nem o nome do grupo.
    """

    return hashlib.sha256(f"{module}\n{group_key}".encode()).hexdigest()
