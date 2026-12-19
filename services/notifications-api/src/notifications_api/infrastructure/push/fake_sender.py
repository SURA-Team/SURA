"""Emissor simulado de push (SPEC-040, T047; D8).

Usado em `local` e `test`: guarda os pushes em memoria, para os testes e o roteiro do
quickstart conferirem o conteudo, e registra no log o tipo, o resumo do token, a chave do
cartao e o som, sem os textos, que trazem nomes. Nunca chama o FCM nem o APNs.
"""

from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass

from sura_common.logging import build_log_record

from notifications_api.domain.push import PushDevice, PushMessage, PushOutcome

LOGGER_NAME = "notifications_api.push.fake"
SERVICE_NAME = "notifications-api"


@dataclass(frozen=True, slots=True)
class SentPush:
    device: PushDevice
    message: PushMessage


class FakePushSender:
    """Guarda os pushes; `rejected_tokens` e `failing_tokens` simulam o fornecedor."""

    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or logging.getLogger(LOGGER_NAME)
        self._lock = threading.Lock()
        self.sent: list[SentPush] = []
        self.rejected_tokens: set[str] = set()
        self.failing_tokens: set[str] = set()

    def send(self, device: PushDevice, message: PushMessage) -> PushOutcome:
        if device.push_token in self.rejected_tokens:
            outcome = PushOutcome.TOKEN_REJECTED
        elif device.push_token in self.failing_tokens:
            outcome = PushOutcome.FAILED
        else:
            outcome = PushOutcome.SENT
            with self._lock:
                self.sent.append(SentPush(device, message))

        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Push simulado",
            eventType="push_simulated",
            type=message.type,
            platform=device.platform,
            tokenRef=device.token_ref,
            cardKey=message.card_key,
            withSound=message.with_sound,
            outcome=str(outcome),
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))
        return outcome

    def clear(self) -> None:
        with self._lock:
            self.sent.clear()

    def messages_for(self, push_token: str) -> list[PushMessage]:
        with self._lock:
            return [item.message for item in self.sent if item.device.push_token == push_token]
