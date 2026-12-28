"""Dependencias FastAPI do chat-api: configuracao, banco, clientes e usuario autenticado."""

from __future__ import annotations

from datetime import timedelta
from functools import lru_cache
from typing import Annotated

import httpx
from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session, sessionmaker
from sura_common.service_auth import ServiceTokenProvider
from sura_common.tracing import CORRELATION_ID_HEADER, get_or_create_correlation_id

from chat_api.application.attachment_service import (
    AttachmentFiles,
    AttachmentLinker,
    AttachmentService,
)
from chat_api.application.conversation_queries import (
    ConversationDetailsQueries,
    ConversationQueries,
)
from chat_api.application.conversation_request_queries import ConversationRequestQueries
from chat_api.application.conversation_request_service import ConversationRequestService
from chat_api.application.direct_conversation_service import DirectConversationService
from chat_api.application.directory_queries import DirectoryQueries
from chat_api.application.group_and_channel_service import GroupAndChannelService
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.application.message_change_service import MessageChangeService
from chat_api.application.message_service import MessageService
from chat_api.application.notification_publisher import (
    MessageNotifications,
    NotificationOutboxDispatcher,
)
from chat_api.application.ports.audit_trail import AuditTrail
from chat_api.application.ports.directory import UserDirectory
from chat_api.application.ports.notifications import NotificationPublishing
from chat_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolver,
)
from chat_api.application.ports.repositories import RequestStatusReader, UnitOfWork
from chat_api.application.ports.tasks_client import TasksClient
from chat_api.application.profile_resolver import FreshUserLookup, ProfileResolver
from chat_api.application.realtime_connection_service import RealtimeConnectionService
from chat_api.application.receipt_service import ReceiptService
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.attachment_log import AttachmentLog
from chat_api.infrastructure.audit import StructuredLogAuditTrail
from chat_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from chat_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from chat_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog
from chat_api.infrastructure.clients.files_api_link import FilesApiLinkClient
from chat_api.infrastructure.clients.files_api_read_url import FilesApiReadUrlClient
from chat_api.infrastructure.clients.files_api_summary import FilesApiSummaryClient
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller
from chat_api.infrastructure.clients.notifications_api_publisher import (
    build_notifications_publisher,
)
from chat_api.infrastructure.clients.org_api_structure_lookup import (
    OrgApiStructureLookupClient,
)
from chat_api.infrastructure.clients.service_token import (
    FILES_AUDIENCE,
    ORG_AUDIENCE,
    TASKS_AUDIENCE,
    USERS_AUDIENCE,
    build_service_token_provider,
)
from chat_api.infrastructure.clients.tasks_client import TasksApiClient
from chat_api.infrastructure.clients.users_api_directory import UsersApiDirectoryClient
from chat_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from chat_api.infrastructure.notification_outbox_log import NotificationOutboxLogger
from chat_api.infrastructure.postgres_notification_outbox import (
    PostgresNotificationOutbox,
)
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from chat_api.infrastructure.realtime.realtime_log import RealtimeLog
from chat_api.infrastructure.receipt_log import ReceiptLog
from chat_api.infrastructure.request_log import RequestLog
from chat_api.infrastructure.request_status_reader import (
    ParticipationRequestStatusReader,
)
from chat_api.settings import ChatSettings, DependencySettings, load_chat_settings

# Onde o identificador de correlacao da requisicao fica guardado, decidido uma vez so.
CORRELATION_ID_STATE = "correlation_id"
# Onde `get_principal` deixa quem chamou, para a auditoria do 403.
PRINCIPAL_STATE = "principal"


@lru_cache
def get_chat_settings() -> ChatSettings:
    return load_chat_settings()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    settings = get_chat_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL deve ser informado para o chat-api.")

    return create_session_factory(create_database_engine(settings.database_url))


def get_unit_of_work(
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> UnitOfWork:
    return PostgresUnitOfWork(session_factory)


@lru_cache
def get_realtime_log() -> RealtimeLog:
    return RealtimeLog(env=get_chat_settings().sura_env)


def get_realtime_connection_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> RealtimeConnectionService:
    return RealtimeConnectionService(
        unit_of_work, public_url=settings.realtime_public_url
    )


@lru_cache
def get_receipt_log() -> ReceiptLog:
    return ReceiptLog(env=get_chat_settings().sura_env)


def get_request_status_reader() -> RequestStatusReader:
    """Situacao de Solicitacoes (SPEC-023): o `request_status` da participacao (T059)."""

    return ParticipationRequestStatusReader()


def get_receipt_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    request_status: Annotated[RequestStatusReader, Depends(get_request_status_reader)],
    log: Annotated[ReceiptLog, Depends(get_receipt_log)],
) -> ReceiptService:
    """Recibos de entrega e leitura (SPEC-025, T031)."""

    return ReceiptService(unit_of_work, request_status, log)


def get_member_sync_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    connections: Annotated[
        RealtimeConnectionService, Depends(get_realtime_connection_service)
    ],
    log: Annotated[RealtimeLog, Depends(get_realtime_log)],
) -> MemberSyncService:
    # A inativacao fecha as conexoes em tempo real do colaborador (SPEC-024, FR-008).
    return MemberSyncService(unit_of_work, connections=connections, log=log)


@lru_cache
def get_audit_trail() -> AuditTrail:
    return StructuredLogAuditTrail(env=get_chat_settings().sura_env)


def build_http_client(dependency: DependencySettings) -> httpx.Client:
    """Cliente HTTP sincrono de uma dependencia, com a URL-base e o timeout configurados."""

    return httpx.Client(
        base_url=dependency.base_url, timeout=dependency.timeout_seconds
    )


def build_circuit_breaker(dependency: DependencySettings) -> CircuitBreaker:
    return CircuitBreaker(
        failure_threshold=dependency.circuit_failure_threshold,
        reset_timeout_seconds=dependency.circuit_reset_seconds,
    )


@lru_cache
def get_permission_resolver() -> PermissionResolver:
    settings = get_chat_settings()

    return AuthApiPermissionResolver(
        client=build_http_client(settings.auth_api),
        circuit_breaker=build_circuit_breaker(settings.auth_api),
        max_retries=settings.auth_api.max_retries,
        failure_log=DependencyFailureLog("auth-api", env=settings.sura_env),
    )


@lru_cache
def get_service_token_provider() -> ServiceTokenProvider | None:
    """Um provedor por processo, para o token em cache valer entre requisicoes (ADR-031)."""

    return build_service_token_provider(get_chat_settings())


def build_internal_caller(
    name: str, dependency: DependencySettings, env: str, audience: str
) -> InternalHttpCaller:
    """Chamadas a um servico, com um circuit breaker unico para todo o processo.

    `audience` e o identificador do servico de destino, o `aud` do token de servico.
    """

    service_tokens = get_service_token_provider()

    return InternalHttpCaller(
        dependency=name,
        client=build_http_client(dependency),
        circuit_breaker=build_circuit_breaker(dependency),
        max_retries=dependency.max_retries,
        failure_log=DependencyFailureLog(name, env=env),
        service_tokens=service_tokens,
        audience=audience if service_tokens is not None else None,
    )


@lru_cache
def get_user_directory() -> UserDirectory:
    settings = get_chat_settings()
    return UsersApiDirectoryClient(
        build_internal_caller(
            "users-api", settings.users_api, settings.sura_env, USERS_AUDIENCE
        )
    )


@lru_cache
def get_tasks_client() -> TasksClient:
    """SPEC-030 (T074): conferencia da tarefa do aviso, com o token de servico."""

    settings = get_chat_settings()
    return TasksApiClient(
        build_internal_caller(
            "tasks-api", settings.tasks_api, settings.sura_env, TASKS_AUDIENCE
        )
    )


@lru_cache
def get_profile_resolver() -> ProfileResolver:
    """Um resolvedor por processo, para o cache em memoria valer entre requisicoes (R4)."""

    settings = get_chat_settings()
    return ProfileResolver(
        users=get_user_directory(),
        structure=OrgApiStructureLookupClient(
            build_internal_caller(
                "org-api", settings.org_api, settings.sura_env, ORG_AUDIENCE
            )
        ),
        files=FilesApiReadUrlClient(
            build_internal_caller(
                "files-api", settings.files_api, settings.sura_env, FILES_AUDIENCE
            )
        ),
    )


def get_correlation_id(request: Request) -> str:
    """Identificador de correlacao da requisicao.

    Usa o `X-Correlation-ID` recebido quando valido; senao, gera um novo. O valor fica na
    requisicao, para os logs, as dependencias e a resposta usarem o mesmo.
    """

    correlation_id = getattr(request.state, CORRELATION_ID_STATE, None)
    if correlation_id is None:
        correlation_id = get_or_create_correlation_id(
            request.headers.get(CORRELATION_ID_HEADER)
        )
        setattr(request.state, CORRELATION_ID_STATE, correlation_id)

    return correlation_id


def get_access_token(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> str:
    """Bearer token da requisicao; sem ele, responde 401 sem consultar dependencias."""

    access_token = extract_bearer_token(authorization)
    if access_token is None:
        raise AccessTokenRejectedError

    return access_token


def get_principal(
    request: Request,
    resolver: Annotated[PermissionResolver, Depends(get_permission_resolver)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
    access_token: Annotated[str, Depends(get_access_token)],
) -> Principal:
    """Resolve o usuario autenticado pela Auth API (ADR-005 e ADR-007).

    O token e validado pela Auth API em `getCurrentUserPermissions`, como no org-api. Sem
    a claim `sub`, o Chat nao sabe de quem sao as conversas: a requisicao e recusada com
    401 (fail closed). Fica na requisicao para o evento do 403 identificar o usuario.
    """

    principal = resolver.resolve(access_token, correlation_id)
    setattr(request.state, PRINCIPAL_STATE, principal)
    if principal.user_id is None:
        raise AccessTokenRejectedError

    return principal


def extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return None

    return token


def get_conversation_queries(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    member_sync: Annotated[MemberSyncService, Depends(get_member_sync_service)],
    receipts: Annotated[ReceiptService, Depends(get_receipt_service)],
) -> ConversationQueries:
    return ConversationQueries(unit_of_work, profiles, member_sync, receipts=receipts)


def get_direct_conversation_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    queries: Annotated[ConversationQueries, Depends(get_conversation_queries)],
) -> DirectConversationService:
    return DirectConversationService(
        unit_of_work, FreshUserLookup(users, profiles), queries
    )


def get_directory_queries(
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
) -> DirectoryQueries:
    return DirectoryQueries(users, profiles)


def get_group_and_channel_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> GroupAndChannelService:
    return GroupAndChannelService(
        unit_of_work, FreshUserLookup(users, profiles), audit_trail
    )


@lru_cache
def get_notification_publishing() -> NotificationPublishing:
    """Cliente de `publishNotifications`, um por processo (SPEC-028, pesquisa R4)."""

    return build_notifications_publisher(get_chat_settings())


def build_notification_outbox_dispatcher(
    session_factory: sessionmaker[Session], publishing: NotificationPublishing
) -> NotificationOutboxDispatcher:
    return NotificationOutboxDispatcher(
        PostgresNotificationOutbox(session_factory), publishing
    )


def get_message_notifications(
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    publishing: Annotated[NotificationPublishing, Depends(get_notification_publishing)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> MessageNotifications:
    """Avisos da mensagem nova: gravados na transacao e publicados depois (SPEC-028)."""

    return MessageNotifications(
        build_notification_outbox_dispatcher(session_factory, publishing),
        profiles.properties,
        NotificationOutboxLogger(env=settings.sura_env),
    )


@lru_cache
def get_files_api_caller() -> InternalHttpCaller:
    """Chamadas do Chat ao Servico de Arquivos para os anexos (SPEC-029), com o token de
    servico do ADR-031 e um circuit breaker por processo."""

    settings = get_chat_settings()
    return build_internal_caller(
        "files-api", settings.files_api, settings.sura_env, FILES_AUDIENCE
    )


class FilesApiAttachments(FilesApiSummaryClient, FilesApiLinkClient):
    """`AttachmentFiles` sobre o Servico de Arquivos: resumo, URL e vinculo."""


@lru_cache
def get_attachment_files() -> AttachmentFiles:
    return FilesApiAttachments(get_files_api_caller())


@lru_cache
def get_attachment_log() -> AttachmentLog:
    return AttachmentLog(env=get_chat_settings().sura_env)


def get_attachment_linker(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    files: Annotated[AttachmentFiles, Depends(get_attachment_files)],
    log: Annotated[AttachmentLog, Depends(get_attachment_log)],
) -> AttachmentLinker:
    return AttachmentLinker(unit_of_work, files, log)


@lru_cache
def get_attachment_service_instance() -> AttachmentService:
    """Um por processo: a consulta de estado na leitura e limitada por anexo (R4)."""

    settings = get_chat_settings()
    return AttachmentService(
        PostgresUnitOfWork(get_session_factory()),
        get_attachment_files(),
        get_attachment_log(),
        verify_timeout=timedelta(seconds=settings.attachment_verify_timeout_seconds),
    )


def get_attachment_service() -> AttachmentService:
    return get_attachment_service_instance()


def get_message_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
    receipts: Annotated[ReceiptService, Depends(get_receipt_service)],
    notifications: Annotated[MessageNotifications, Depends(get_message_notifications)],
    attachments: Annotated[AttachmentLinker, Depends(get_attachment_linker)],
) -> MessageService:
    return MessageService(
        unit_of_work,
        FreshUserLookup(users, profiles),
        profiles,
        edit_window_seconds=settings.message_edit_window_seconds,
        receipts=receipts,
        request_log=RequestLog(env=settings.sura_env),
        notifications=notifications,
        attachments=attachments,
    )


def get_conversation_details_queries(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
) -> ConversationDetailsQueries:
    return ConversationDetailsQueries(unit_of_work, profiles)


def get_request_log() -> RequestLog:
    return RequestLog(env=get_chat_settings().sura_env)


def get_conversation_request_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    log: Annotated[RequestLog, Depends(get_request_log)],
    receipts: Annotated[ReceiptService, Depends(get_receipt_service)],
) -> ConversationRequestService:
    return ConversationRequestService(unit_of_work, log, receipts=receipts)


def get_conversation_request_queries(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    receipts: Annotated[ReceiptService, Depends(get_receipt_service)],
) -> ConversationRequestQueries:
    return ConversationRequestQueries(unit_of_work, profiles, receipts=receipts)


def get_message_change_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> MessageChangeService:
    """Edicao e exclusao da mensagem (SPEC-031), com a consulta sem cache do envio."""

    return MessageChangeService(
        unit_of_work,
        FreshUserLookup(users, profiles),
        profiles,
        audit_trail,
        edit_window_seconds=settings.message_edit_window_seconds,
    )
