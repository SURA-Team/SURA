"""Porta do emissor de push (D8): FCM no Android, APNs no iPhone ou o simulado.

A mensagem ja vem montada pelo despacho, com o conteudo minimo do catalogo (D6) e o
agrupamento de D7. O emissor so entrega e informa o resultado; o token recusado pelo
fornecedor faz o despacho apagar o registro do aparelho (ADR-060, item 5).
"""

from __future__ import annotations

from typing import Protocol

from notifications_api.domain.push import PushDevice, PushMessage, PushOutcome

__all__ = ["PushDevice", "PushMessage", "PushOutcome", "PushSender"]


class PushSender(Protocol):
    def send(self, device: PushDevice, message: PushMessage) -> PushOutcome:
        """Entrega o push a um aparelho; nao levanta erro: o resultado diz o que houve."""
        ...
