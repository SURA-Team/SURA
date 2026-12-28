"""Rotas da busca no historico (SPEC-033, tag "Busca"; T020 e T039).

O caso de uso e montado aqui, com as dependencias de `api/dependencies.py`, como em
`saved_messages.py`, para nao mudar aquele arquivo. Ler e buscar exigem so a autenticacao
(`x-sura-permissao` do contrato); o alcance e decidido no servidor, em cada chamada.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_chat_settings,
    get_correlation_id,
    get_principal,
    get_profile_resolver,
    get_unit_of_work,
)
from chat_api.api.schemas.search import (
    MessageSearchQuery,
    SearchPeopleQuery,
    present_people_page,
    present_search_page,
)
from chat_api.api.validation import validate_query
from chat_api.application.message_search_service import MessageSearchService
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.search_log import SearchLog
from chat_api.settings import ChatSettings

router = APIRouter(prefix="/api/v1/chat/search", tags=["Busca"])


def get_message_search_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> MessageSearchService:
    return MessageSearchService(unit_of_work, profiles, SearchLog(env=settings.sura_env))


PrincipalDep = Annotated[Principal, Depends(get_principal)]
SearchServiceDep = Annotated[MessageSearchService, Depends(get_message_search_service)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]


@router.get("/messages", operation_id="searchMessages")
def search_messages(
    request: Request,
    principal: PrincipalDep,
    service: SearchServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Mensagens que a pessoa pode ler, pelo texto e pelos filtros, por cursor."""

    query = validate_query(MessageSearchQuery, request)
    page = service.search_messages(
        principal,
        q=query.q,
        filters=query.filters(),
        cursor=query.cursor,
        limit=query.limit,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_search_page(page))


@router.get("/people", operation_id="listSearchPeople")
def list_search_people(
    request: Request,
    principal: PrincipalDep,
    service: SearchServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """As pessoas do filtro "Pessoa", ordenadas pelo nome, por cursor."""

    query = validate_query(SearchPeopleQuery, request)
    page = service.list_search_people(
        principal,
        search=query.search,
        cursor=query.cursor,
        limit=query.limit,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_people_page(page))
