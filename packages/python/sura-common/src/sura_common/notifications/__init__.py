"""Cliente de publicacao de avisos no Servico de Notificacoes (SPEC-040, D3)."""

from sura_common.notifications.publisher import (
    DEFAULT_TIMEOUT_SECONDS,
    MAX_EVENTS_PER_REQUEST,
    NOTIFICATIONS_AUDIENCE,
    PUBLISH_PATH,
    EventPublishResult,
    NotificationEvent,
    NotificationPublisher,
    NotificationRecipient,
    PublishHttpResponse,
    PublishOutcome,
    PublishTransportError,
    SendPublishRequest,
)

__all__ = [
    "DEFAULT_TIMEOUT_SECONDS",
    "MAX_EVENTS_PER_REQUEST",
    "NOTIFICATIONS_AUDIENCE",
    "PUBLISH_PATH",
    "EventPublishResult",
    "NotificationEvent",
    "NotificationPublisher",
    "NotificationRecipient",
    "PublishHttpResponse",
    "PublishOutcome",
    "PublishTransportError",
    "SendPublishRequest",
]
