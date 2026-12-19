"""Escolha do emissor por plataforma e ambiente (SPEC-040, T050; D8).

- `local` e `test`: o emissor simulado nas duas plataformas;
- fora deles: FCM no Android e APNs no iPhone, cada um so com a credencial dele. A
  plataforma sem credencial fica desligada (`DISABLED`), com aviso no log na subida.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping

import httpx
from sura_common.logging import build_log_record

from notifications_api.application.ports.push_sender import PushSender
from notifications_api.domain.push import (
    PLATFORM_ANDROID,
    PLATFORM_IOS,
    PushDevice,
    PushMessage,
    PushOutcome,
)
from notifications_api.infrastructure.json_logging import json_stdout_logger
from notifications_api.infrastructure.push.apns_sender import ApnsPushSender
from notifications_api.infrastructure.push.delivery_log import DeliveryLog
from notifications_api.infrastructure.push.fake_sender import (
    LOGGER_NAME as FAKE_LOGGER_NAME,
)
from notifications_api.infrastructure.push.fake_sender import FakePushSender
from notifications_api.infrastructure.push.fcm_sender import FcmPushSender
from notifications_api.settings import NotificationsSettings

LOGGER_NAME = "notifications_api.push"
SERVICE_NAME = "notifications-api"


class RoutingPushSender:
    """Entrega pelo emissor da plataforma do aparelho; sem emissor, `DISABLED`."""

    def __init__(self, senders: Mapping[str, PushSender]) -> None:
        self._senders = dict(senders)

    @property
    def platforms(self) -> frozenset[str]:
        return frozenset(self._senders)

    def sender_for(self, platform: str) -> PushSender | None:
        return self._senders.get(platform)

    def send(self, device: PushDevice, message: PushMessage) -> PushOutcome:
        sender = self._senders.get(device.platform)
        if sender is None:
            return PushOutcome.DISABLED
        return sender.send(device, message)


def build_push_sender(
    settings: NotificationsSettings,
    *,
    logger: logging.Logger | None = None,
    fcm_client: httpx.Client | None = None,
    apns_client: httpx.Client | None = None,
) -> RoutingPushSender:
    """Monta o emissor do ambiente; os clientes HTTP podem ser trocados nos testes."""

    logger = logger or logging.getLogger(LOGGER_NAME)
    if settings.uses_fake_push:
        # Na saida padrao, como os demais logs do servico: sem handler proprio, o INFO
        # do push simulado se perdia no logger raiz, e o roteiro do quickstart nao o via.
        fake = FakePushSender(env=settings.sura_env, logger=json_stdout_logger(FAKE_LOGGER_NAME))
        return RoutingPushSender({PLATFORM_ANDROID: fake, PLATFORM_IOS: fake})

    # O log de cada pedido do httpx traz a URL, e a do APNs tem o token do aparelho.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    delivery_log = DeliveryLog(settings.sura_env)
    senders: dict[str, PushSender] = {}
    if settings.fcm.configured:
        senders[PLATFORM_ANDROID] = FcmPushSender(
            settings.fcm,
            fcm_client or httpx.Client(timeout=settings.push_timeout_seconds),
            log=delivery_log,
        )
    else:
        _warn_disabled(logger, settings.sura_env, PLATFORM_ANDROID)
    if settings.apns.configured:
        senders[PLATFORM_IOS] = ApnsPushSender(
            settings.apns,
            apns_client or httpx.Client(http2=True, timeout=settings.push_timeout_seconds),
            log=delivery_log,
        )
    else:
        _warn_disabled(logger, settings.sura_env, PLATFORM_IOS)
    return RoutingPushSender(senders)


def _warn_disabled(logger: logging.Logger, env: str, platform: str) -> None:
    record = build_log_record(
        level="WARNING",
        service=SERVICE_NAME,
        env=env,
        message="Push desligado: plataforma sem credencial",
        eventType="push_platform_disabled",
        platform=platform,
    )
    logger.warning(json.dumps(record, ensure_ascii=False))
