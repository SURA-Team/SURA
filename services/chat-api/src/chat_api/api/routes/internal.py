"""Rota interna `syncChatMember` (`PUT /api/v1/chat/members/{userId}`; ADR-031).

Chamada so pelo Servico de Usuarios, com o estado atual do colaborador. Nao passa pelo
gateway. Responde 204 tambem quando o estado ja estava aplicado ou o aviso e mais antigo
que o ultimo aplicado.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status

from chat_api.api.dependencies import get_correlation_id, get_member_sync_service
from chat_api.api.internal_auth import require_internal_consumer
from chat_api.api.schemas.conversations import MemberSyncInput
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.member import MemberState, MemberStatus

router = APIRouter(prefix="/api/v1/chat", tags=["Interno"])


@router.put(
    "/members/{userId}",
    operation_id="syncChatMember",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_internal_consumer("syncChatMember"))],
)
def sync_chat_member(
    request: Request,
    user_id: Annotated[str, Path(alias="userId", min_length=1, max_length=64)],
    body: Annotated[MemberSyncInput, Body()],
    service: Annotated[MemberSyncService, Depends(get_member_sync_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> Response:
    validate_query(NoQuery, request)
    service.apply(
        user_id,
        MemberState(MemberStatus(body.status), body.propertyId, body.effectiveAt),
        correlation_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
