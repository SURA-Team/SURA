"""Rotas das mensagens fixadas e salvas (SPEC-034, tag "Mensagens fixadas e salvas").

O roteador e registrado no `create_app` na Base (T011). Fixar e desafixar entram com a
historia 1 (T030); favoritas, com a historia 2 (T046); categorias, com a historia 3 (T060).

O caso de uso e montado aqui, com as dependencias de `api/dependencies.py`, para nao
mudar aquele arquivo, dividido com a SPEC-031 (plano, "Arquivos divididos com a SPEC-031").
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_chat_settings,
    get_correlation_id,
    get_principal,
    get_profile_resolver,
    get_unit_of_work,
)
from chat_api.api.schemas.saved_messages import (
    MessageCategoryInput,
    PinMessageInput,
    SavedMessagesQuery,
    SetMessageCategoriesInput,
    present_category,
    present_category_list,
    present_pinned_messages,
    present_saved_message_page,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.pinned_message_service import PinnedMessageService
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.application.saved_message_service import SavedMessageService
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.saved_messages_log import SavedMessagesLog
from chat_api.settings import ChatSettings

router = APIRouter(prefix="/api/v1/chat", tags=["Mensagens fixadas e salvas"])


def get_pinned_message_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> PinnedMessageService:
    return PinnedMessageService(unit_of_work, profiles, SavedMessagesLog(env=settings.sura_env))


def get_saved_message_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> SavedMessageService:
    return SavedMessageService(unit_of_work, profiles, SavedMessagesLog(env=settings.sura_env))


PrincipalDep = Annotated[Principal, Depends(get_principal)]
SavedServiceDep = Annotated[SavedMessageService, Depends(get_saved_message_service)]
PinnedServiceDep = Annotated[PinnedMessageService, Depends(get_pinned_message_service)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ConversationIdPath = Annotated[str, Path(alias="conversationId", min_length=1, max_length=64)]
MessageIdPath = Annotated[str, Path(alias="messageId", min_length=1, max_length=64)]
CategoryIdPath = Annotated[str, Path(alias="categoryId", min_length=1, max_length=64)]
PIN_PATH = "/conversations/{conversationId}/messages/{messageId}/pin"
FAVORITE_PATH = "/conversations/{conversationId}/messages/{messageId}/favorite"
MESSAGE_CATEGORIES_PATH = "/conversations/{conversationId}/messages/{messageId}/categories"
CATEGORIES_PATH = "/categories"
CATEGORY_PATH = "/categories/{categoryId}"


@router.put(PIN_PATH, operation_id="pinMessage")
def pin_message(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    body: Annotated[PinMessageInput, Body()],
    principal: PrincipalDep,
    service: PinnedServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Fixa a mensagem, ou troca o tempo da ja fixada; devolve as fixadas (200)."""

    validate_query(NoQuery, request)
    views = service.pin_message(
        principal,
        conversation_id,
        message_id,
        body.duration,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response({"items": present_pinned_messages(views)})


@router.delete(PIN_PATH, operation_id="unpinMessage", status_code=status.HTTP_204_NO_CONTENT)
def unpin_message(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: PrincipalDep,
    service: PinnedServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Desafixa; a mensagem que nao estava fixada tambem responde 204."""

    validate_query(NoQuery, request)
    service.unpin_message(
        principal,
        conversation_id,
        message_id,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put(
    FAVORITE_PATH, operation_id="favoriteMessage", status_code=status.HTTP_204_NO_CONTENT
)
def favorite_message(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: PrincipalDep,
    service: SavedServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Favorita a mensagem que a pessoa le; favoritar de novo tambem responde 204."""

    validate_query(NoQuery, request)
    service.favorite_message(
        principal, conversation_id, message_id, correlation_id=correlation_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    FAVORITE_PATH, operation_id="unfavoriteMessage", status_code=status.HTTP_204_NO_CONTENT
)
def unfavorite_message(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: PrincipalDep,
    service: SavedServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Tira a favorita da pessoa; sem marcacao, tambem 204, sem revelar nada."""

    validate_query(NoQuery, request)
    service.unfavorite_message(
        principal, conversation_id, message_id, correlation_id=correlation_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/favorites", operation_id="listFavoriteMessages")
def list_favorite_messages(
    request: Request,
    principal: PrincipalDep,
    service: SavedServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Favoritas da pessoa, de todas as conversas, por cursor."""

    query = validate_query(SavedMessagesQuery, request)
    page = service.list_favorite_messages(
        principal,
        cursor=query.cursor,
        limit=query.limit,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_saved_message_page(page))


@router.put(
    MESSAGE_CATEGORIES_PATH,
    operation_id="setMessageCategories",
    status_code=status.HTTP_204_NO_CONTENT,
)
def set_message_categories(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    body: Annotated[SetMessageCategoriesInput, Body()],
    principal: PrincipalDep,
    service: SavedServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Deixa a mensagem exatamente nas categorias pedidas da pessoa; vazia tira de todas."""

    validate_query(NoQuery, request)
    service.set_message_categories(
        principal,
        conversation_id,
        message_id,
        body.categoryIds,
        correlation_id=correlation_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(CATEGORIES_PATH, operation_id="listMessageCategories")
def list_message_categories(
    request: Request,
    principal: PrincipalDep,
    service: SavedServiceDep,
) -> SuccessResponse:
    """Categorias da pessoa, da mais antiga para a mais nova, com `maxCategories`."""

    validate_query(NoQuery, request)
    return build_success_response(present_category_list(service.list_categories(principal)))


@router.post(
    CATEGORIES_PATH,
    operation_id="createMessageCategory",
    status_code=status.HTTP_201_CREATED,
)
def create_message_category(
    request: Request,
    body: Annotated[MessageCategoryInput, Body()],
    principal: PrincipalDep,
    service: SavedServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Cria uma categoria pessoal (201)."""

    validate_query(NoQuery, request)
    record = service.create_category(principal, body.name, correlation_id=correlation_id)
    return build_success_response(present_category(record))


@router.patch(CATEGORY_PATH, operation_id="renameMessageCategory")
def rename_message_category(
    request: Request,
    category_id: CategoryIdPath,
    body: Annotated[MessageCategoryInput, Body()],
    principal: PrincipalDep,
    service: SavedServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Renomeia a categoria da pessoa; as mensagens continuam marcadas."""

    validate_query(NoQuery, request)
    record = service.rename_category(
        principal, category_id, body.name, correlation_id=correlation_id
    )
    return build_success_response(present_category(record))


@router.delete(
    CATEGORY_PATH,
    operation_id="deleteMessageCategory",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_message_category(
    request: Request,
    category_id: CategoryIdPath,
    principal: PrincipalDep,
    service: SavedServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Exclui a categoria e as marcacoes dela, sem apagar mensagens."""

    validate_query(NoQuery, request)
    service.delete_category(principal, category_id, correlation_id=correlation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(f"{CATEGORY_PATH}/messages", operation_id="listCategoryMessages")
def list_category_messages(
    request: Request,
    category_id: CategoryIdPath,
    principal: PrincipalDep,
    service: SavedServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Mensagens da categoria da pessoa, de todas as conversas, por cursor."""

    query = validate_query(SavedMessagesQuery, request)
    page = service.list_category_messages(
        principal,
        category_id,
        cursor=query.cursor,
        limit=query.limit,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_saved_message_page(page))
