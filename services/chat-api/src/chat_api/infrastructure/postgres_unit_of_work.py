"""Unidade de trabalho PostgreSQL: uma sessao e uma transacao para todos os repositorios."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session, sessionmaker

from chat_api.application.ports.repositories import Repositories
from chat_api.infrastructure.postgres_attachment_repository import (
    PostgresAttachmentRepository,
)
from chat_api.infrastructure.postgres_conversation_repository import (
    PostgresConversationRepository,
)
from chat_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)
from chat_api.infrastructure.postgres_link_preview_repository import (
    PostgresLinkPreviewRepository,
)
from chat_api.infrastructure.postgres_member_repository import PostgresMemberRepository
from chat_api.infrastructure.postgres_message_reader import PostgresMessageReader
from chat_api.infrastructure.postgres_message_repository import (
    PostgresMessageRepository,
)
from chat_api.infrastructure.postgres_message_search_repository import (
    PostgresMessageSearchRepository,
)
from chat_api.infrastructure.postgres_message_version_repository import (
    PostgresMessageVersionRepository,
)
from chat_api.infrastructure.postgres_mute_repository import PostgresMuteRepository
from chat_api.infrastructure.postgres_notification_outbox import (
    PostgresNotificationOutboxWriter,
)
from chat_api.infrastructure.postgres_pinned_message_repository import (
    PostgresPinnedMessageRepository,
)
from chat_api.infrastructure.postgres_presence_repository import (
    PostgresPresenceRepository,
)
from chat_api.infrastructure.postgres_reaction_repository import (
    PostgresReactionRepository,
)
from chat_api.infrastructure.postgres_realtime_repository import (
    PostgresRealtimeRepository,
)
from chat_api.infrastructure.postgres_receipt_repository import (
    PostgresReceiptRepository,
)
from chat_api.infrastructure.postgres_saved_message_repository import (
    PostgresSavedMessageRepository,
)
from chat_api.infrastructure.postgres_task_notice_repository import (
    PostgresTaskNoticeRepository,
)
from chat_api.infrastructure.realtime.postgres_notifier import PostgresRealtimeNotifier


class PostgresUnitOfWork:
    """Abre a transacao: confirma ao sair sem erro e desfaz tudo se houver erro."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    @contextmanager
    def __call__(self) -> Iterator[Repositories]:
        with self._session_factory.begin() as session:
            yield Repositories(
                members=PostgresMemberRepository(session),
                conversations=PostgresConversationRepository(session),
                history=PostgresHistoryRepository(session),
                messages=PostgresMessageRepository(session),
                realtime=PostgresRealtimeRepository(session),
                # O aviso entre instancias vai na mesma transacao (SPEC-024, pesquisa R2).
                notifier=PostgresRealtimeNotifier(session),
                # SPEC-034: fixadas, marcacoes pessoais e a mensagem que a pessoa le.
                pinned_messages=PostgresPinnedMessageRepository(session),
                saved_messages=PostgresSavedMessageRepository(session),
                message_reader=PostgresMessageReader(session),
                link_previews=PostgresLinkPreviewRepository(session),
                message_versions=PostgresMessageVersionRepository(session),
                receipts=PostgresReceiptRepository(session),
                reactions=PostgresReactionRepository(session),
                # SPEC-033: busca no historico.
                message_search=PostgresMessageSearchRepository(session),
                # SPEC-027: presenca das conexoes.
                presence=PostgresPresenceRepository(session),
                # SPEC-028: silencio das conversas e total de nao lidas.
                mutes=PostgresMuteRepository(session),
                # SPEC-028: o pedido de envio dos avisos, na transacao da mensagem.
                notification_outbox=PostgresNotificationOutboxWriter(session),
                # SPEC-030: o aviso de tarefa criada, na transacao da mensagem.
                task_notices=PostgresTaskNoticeRepository(session),
                # SPEC-029: anexos e desvinculos pendentes.
                attachments=PostgresAttachmentRepository(session),
            )
