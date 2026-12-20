"""Dependencias FastAPI do tasks-api: configuracao, banco, identidade, permissao,
auditoria e casos de uso.

Os clientes de Usuarios, Estrutura e Arquivos levam o token de servico do tasks-api
quando `SERVICE_CLIENT_SECRET` esta configurado (ADR-031), com um circuit breaker por
dependencia para todo o processo. A publicacao dos avisos de tarefa no Servico de
Notificacoes usa o mesmo token, sem circuit breaker: quem repete e a rotina do pedido de
envio (SPEC-037, D3).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from functools import lru_cache
from typing import Annotated

import httpx
from fastapi import BackgroundTasks, Depends, Header, Request
from sqlalchemy.orm import Session, sessionmaker
from sura_common.service_auth import ServiceTokenProvider
from sura_common.tracing import CORRELATION_ID_HEADER, get_or_create_correlation_id

from tasks_api.api.deferred_notifications import DeferredNotificationPublisher
from tasks_api.api.etag import parse_if_match
from tasks_api.application.change_task_status import ChangeTaskStatus
from tasks_api.application.create_task import CreateTask, utc_now
from tasks_api.application.delete_task import DeleteTask
from tasks_api.application.errors import PermissionDeniedError
from tasks_api.application.get_task import GetTask
from tasks_api.application.get_team_access import GetTeamAccess
from tasks_api.application.get_team_panel import GetTeamPanel
from tasks_api.application.list_assignee_options import ListAssigneeOptions
from tasks_api.application.list_my_tasks import ListMyTasks
from tasks_api.application.list_search_assignees import ListSearchAssignees
from tasks_api.application.list_team_member_tasks import ListTeamMemberTasks
from tasks_api.application.notification_outbox import NotificationOutboxDispatcher
from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.application.ports.job_titles import JobTitles
from tasks_api.application.ports.managed_units import ManagedUnits
from tasks_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
    NotificationPublishing,
)
from tasks_api.application.ports.organizational_manager import OrganizationalManagers
from tasks_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolver,
)
from tasks_api.application.ports.photo_urls import PhotoUrls
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.ports.search_log import SearchLog
from tasks_api.application.ports.team_log import TeamLog
from tasks_api.application.ports.user_directory import UserDirectory
from tasks_api.application.return_task import ReturnTask
from tasks_api.application.search_tasks import SearchTasks
from tasks_api.application.stale_deadline_notices import StaleDeadlineNotices
from tasks_api.application.task_people import TaskPeople
from tasks_api.application.team_scope import TeamScope
from tasks_api.application.update_task import UpdateTask
from tasks_api.domain.permissions import Principal
from tasks_api.infrastructure.audit import StructuredLogAuditTrail
from tasks_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from tasks_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from tasks_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog
from tasks_api.infrastructure.clients.files_api_read_url import FilesApiReadUrlClient
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller
from tasks_api.infrastructure.clients.notifications_api_publisher import (
    build_notifications_publisher,
)
from tasks_api.infrastructure.clients.org_api_job_titles import OrgApiJobTitlesClient
from tasks_api.infrastructure.clients.org_api_managed_units import (
    OrgApiManagedUnitsClient,
)
from tasks_api.infrastructure.clients.org_api_manager import OrgApiManagerClient
from tasks_api.infrastructure.clients.service_token import (
    FILES_AUDIENCE,
    ORG_AUDIENCE,
    USERS_AUDIENCE,
    build_service_token_provider,
)
from tasks_api.infrastructure.clients.users_api_directory import UsersApiDirectoryClient
from tasks_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from tasks_api.infrastructure.immediate_notification_publisher import (
    ImmediateNotificationPublisher,
)
from tasks_api.infrastructure.postgres_notification_outbox import (
    PostgresNotificationOutbox,
)
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from tasks_api.infrastructure.search_log import StructuredSearchLog
from tasks_api.infrastructure.team_log import StructuredTeamLog
from tasks_api.settings import DependencySettings, TasksSettings, load_tasks_settings

CORRELATION_ID_STATE = "correlation_id"
PRINCIPAL_STATE = "principal"


@lru_cache
def get_tasks_settings() -> TasksSettings:
    return load_tasks_settings()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    settings = get_tasks_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL deve ser informado para o tasks-api.")

    return create_session_factory(create_database_engine(settings.database_url))


def get_unit_of_work(
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> UnitOfWork:
    return PostgresUnitOfWork(session_factory)


@lru_cache
def get_audit_trail() -> AuditTrail:
    return StructuredLogAuditTrail(env=get_tasks_settings().sura_env)


def build_http_client(dependency: DependencySettings) -> httpx.Client:
    """Cliente HTTP sincrono de uma dependencia, com a URL-base e o timeout configurados."""

    return httpx.Client(base_url=dependency.base_url, timeout=dependency.timeout_seconds)


def build_circuit_breaker(dependency: DependencySettings) -> CircuitBreaker:
    return CircuitBreaker(
        failure_threshold=dependency.circuit_failure_threshold,
        reset_timeout_seconds=dependency.circuit_reset_seconds,
    )


@lru_cache
def get_service_token_provider() -> ServiceTokenProvider | None:
    """Um provedor por processo, para o token em cache valer entre requisicoes (ADR-031)."""

    return build_service_token_provider(get_tasks_settings())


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
    settings = get_tasks_settings()
    return UsersApiDirectoryClient(
        build_internal_caller("users-api", settings.users_api, settings.sura_env, USERS_AUDIENCE)
    )


@lru_cache
def get_job_titles() -> JobTitles:
    settings = get_tasks_settings()
    return OrgApiJobTitlesClient(
        build_internal_caller("org-api", settings.org_api, settings.sura_env, ORG_AUDIENCE)
    )


@lru_cache
def get_organizational_managers() -> OrganizationalManagers:
    """Gestor organizacional, para a reconciliacao (D11); o mesmo `org-api` dos cargos."""

    settings = get_tasks_settings()
    return OrgApiManagerClient(
        build_internal_caller("org-api", settings.org_api, settings.sura_env, ORG_AUDIENCE)
    )


@lru_cache
def get_managed_units() -> ManagedUnits:
    """Unidades do gestor, para o Painel da equipe (SPEC-038, D2); o mesmo `org-api`."""

    settings = get_tasks_settings()
    return OrgApiManagedUnitsClient(
        build_internal_caller("org-api", settings.org_api, settings.sura_env, ORG_AUDIENCE)
    )


def get_team_scope(
    managed_units: Annotated[ManagedUnits, Depends(get_managed_units)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
) -> TeamScope:
    return TeamScope(managed_units, users)


@lru_cache
def get_team_log() -> TeamLog:
    return StructuredTeamLog(env=get_tasks_settings().sura_env)


@lru_cache
def get_photo_urls() -> PhotoUrls:
    settings = get_tasks_settings()
    return FilesApiReadUrlClient(
        build_internal_caller("files-api", settings.files_api, settings.sura_env, FILES_AUDIENCE)
    )


def get_clock() -> Callable[[], datetime]:
    """Relogio do servico; os testes trocam para fixar o instante."""

    return utc_now


@lru_cache
def get_notification_publisher() -> NotificationPublishing:
    """Cliente de `publishNotifications`, um por processo, com o token de servico."""

    return build_notifications_publisher(get_tasks_settings(), get_service_token_provider())


def build_notification_outbox_dispatcher(
    session_factory: sessionmaker[Session],
    publisher: NotificationPublishing,
    clock: Callable[[], datetime] = utc_now,
) -> NotificationOutboxDispatcher:
    """Publicacao dos pedidos de envio dos avisos de tarefa (SPEC-037, D3)."""

    return NotificationOutboxDispatcher(
        outbox=PostgresNotificationOutbox(session_factory),
        publisher=publisher,
        clock=clock,
        stale_notices=StaleDeadlineNotices(PostgresUnitOfWork(session_factory)),
    )


def build_immediate_notifications(
    session_factory: sessionmaker[Session],
    publisher: NotificationPublishing,
    env: str,
    clock: Callable[[], datetime] = utc_now,
) -> ImmediateNotificationPublishing:
    """Publicacao logo depois da alteracao; o que falhar fica para a rotina (SC-002)."""

    return ImmediateNotificationPublisher(
        build_notification_outbox_dispatcher(session_factory, publisher, clock), env=env
    )


def get_immediate_notifications(
    background_tasks: BackgroundTasks,
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
    publisher: Annotated[NotificationPublishing, Depends(get_notification_publisher)],
    settings: Annotated[TasksSettings, Depends(get_tasks_settings)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
) -> ImmediateNotificationPublishing:
    """Na requisicao, o aviso sai depois da resposta: quem agiu nao espera o envio."""

    return DeferredNotificationPublisher(
        background_tasks,
        build_immediate_notifications(session_factory, publisher, settings.sura_env, clock),
    )


NotificationsDep = Annotated[
    ImmediateNotificationPublishing, Depends(get_immediate_notifications)
]


def get_create_task(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    notifications: NotificationsDep,
) -> CreateTask:
    return CreateTask(unit_of_work, audit_trail, users, now=clock, notifications=notifications)


def get_list_assignee_options(
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    job_titles: Annotated[JobTitles, Depends(get_job_titles)],
    photos: Annotated[PhotoUrls, Depends(get_photo_urls)],
) -> ListAssigneeOptions:
    return ListAssigneeOptions(users, job_titles, photos)


def get_task_people(
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    photos: Annotated[PhotoUrls, Depends(get_photo_urls)],
    job_titles: Annotated[JobTitles, Depends(get_job_titles)],
) -> TaskPeople:
    return TaskPeople(users, photos, job_titles)


def get_get_task(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    people: Annotated[TaskPeople, Depends(get_task_people)],
    team: Annotated[TeamScope, Depends(get_team_scope)],
) -> GetTask:
    return GetTask(unit_of_work, audit_trail, people, team=team)


def get_list_my_tasks(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    people: Annotated[TaskPeople, Depends(get_task_people)],
    settings: Annotated[TasksSettings, Depends(get_tasks_settings)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
) -> ListMyTasks:
    return ListMyTasks(unit_of_work, people, time_zone=settings.time_zone, now=clock)


@lru_cache
def get_search_log() -> SearchLog:
    return StructuredSearchLog(env=get_tasks_settings().sura_env)


def get_search_tasks(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    people: Annotated[TaskPeople, Depends(get_task_people)],
    search_log: Annotated[SearchLog, Depends(get_search_log)],
    team: Annotated[TeamScope, Depends(get_team_scope)],
    settings: Annotated[TasksSettings, Depends(get_tasks_settings)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
) -> SearchTasks:
    return SearchTasks(
        unit_of_work, people, search_log, team=team, time_zone=settings.time_zone, now=clock
    )


def get_list_search_assignees(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    photos: Annotated[PhotoUrls, Depends(get_photo_urls)],
    job_titles: Annotated[JobTitles, Depends(get_job_titles)],
    search_log: Annotated[SearchLog, Depends(get_search_log)],
    team: Annotated[TeamScope, Depends(get_team_scope)],
) -> ListSearchAssignees:
    return ListSearchAssignees(unit_of_work, users, photos, job_titles, search_log, team=team)


def get_change_task_status(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    team: Annotated[TeamScope, Depends(get_team_scope)],
    notifications: NotificationsDep,
) -> ChangeTaskStatus:
    return ChangeTaskStatus(unit_of_work, audit_trail, now=clock, team=team, notifications=notifications)


def get_update_task(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    team: Annotated[TeamScope, Depends(get_team_scope)],
    notifications: NotificationsDep,
) -> UpdateTask:
    return UpdateTask(unit_of_work, audit_trail, users, now=clock, team=team, notifications=notifications)


def get_return_task(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    team: Annotated[TeamScope, Depends(get_team_scope)],
    notifications: NotificationsDep,
) -> ReturnTask:
    return ReturnTask(unit_of_work, audit_trail, now=clock, team=team, notifications=notifications)


def get_delete_task(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    team: Annotated[TeamScope, Depends(get_team_scope)],
) -> DeleteTask:
    return DeleteTask(unit_of_work, audit_trail, now=clock, team=team)


@lru_cache
def get_permission_resolver() -> PermissionResolver:
    settings = get_tasks_settings()

    return AuthApiPermissionResolver(
        client=build_http_client(settings.auth_api),
        circuit_breaker=build_circuit_breaker(settings.auth_api),
        max_retries=settings.auth_api.max_retries,
        failure_log=DependencyFailureLog("auth-api", env=settings.sura_env),
    )


def get_correlation_id(request: Request) -> str:
    """Identificador de correlacao da requisicao.

    Usa o `X-Correlation-ID` recebido quando valido; senao, gera um novo. O valor fica na
    requisicao, para os logs, as dependencias e a resposta usarem o mesmo.
    """

    correlation_id = getattr(request.state, CORRELATION_ID_STATE, None)
    if correlation_id is None:
        correlation_id = get_or_create_correlation_id(request.headers.get(CORRELATION_ID_HEADER))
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
    """Resolve o usuario autenticado pela Auth API (ADR-007 e D3).

    O token e validado pela Auth API em `getCurrentUserPermissions`, como no org-api. Sem
    a claim `sub`, o servico nao sabe quem cria nem quem pede a tarefa: a requisicao e
    recusada com 401 (fail closed), como no Chat. Fica na requisicao para o evento do 403
    identificar o usuario.
    """

    principal = resolver.resolve(access_token, correlation_id)
    setattr(request.state, PRINCIPAL_STATE, principal)
    if principal.user_id is None:
        raise AccessTokenRejectedError

    return principal


def require_permission(permission: str) -> Callable[..., Principal]:
    """Dependencia que exige a permissao, sem escopo, e devolve o usuario autenticado.

    Sem token ou com token recusado, 401; sem a permissao, 403 `FORBIDDEN` com
    `details.requiredPermission` (ADR-019); Auth API indisponivel, 503 (D3).
    """

    def dependency(
        principal: Annotated[Principal, Depends(get_principal)],
    ) -> Principal:
        if not principal.has_unrestricted(permission):
            raise PermissionDeniedError(permission)
        return principal

    return dependency


def get_expected_version(
    if_match: Annotated[str | None, Header(alias="If-Match")] = None,
) -> int | None:
    """Versao do `If-Match`; nula sem o cabecalho.

    Opcional aqui para a ausencia virar 428 no caso de uso, e nao 400 (ADR-017). O valor
    fora do formato vira uma versao que nenhuma tarefa tem, e responde 412.
    """

    return parse_if_match(if_match)


IfMatchDep = Annotated[int | None, Depends(get_expected_version)]


def extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return None

    return token


def get_get_team_access(
    team: Annotated[TeamScope, Depends(get_team_scope)],
) -> GetTeamAccess:
    return GetTeamAccess(team)


def get_get_team_panel(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    team: Annotated[TeamScope, Depends(get_team_scope)],
    job_titles: Annotated[JobTitles, Depends(get_job_titles)],
    photos: Annotated[PhotoUrls, Depends(get_photo_urls)],
    team_log: Annotated[TeamLog, Depends(get_team_log)],
    settings: Annotated[TasksSettings, Depends(get_tasks_settings)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
) -> GetTeamPanel:
    return GetTeamPanel(
        unit_of_work, team, job_titles, photos, team_log, time_zone=settings.time_zone, now=clock
    )


def get_list_team_member_tasks(
    team: Annotated[TeamScope, Depends(get_team_scope)],
    list_my_tasks: Annotated[ListMyTasks, Depends(get_list_my_tasks)],
) -> ListTeamMemberTasks:
    return ListTeamMemberTasks(team, list_my_tasks)
