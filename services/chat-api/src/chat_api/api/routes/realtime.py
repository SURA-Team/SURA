"""Conexao em tempo real do Chat: `createRealtimeTicket` e o WebSocket `/chat/realtime`.

- O ticket vai so na *query string* da conexao; o access token nunca vai na URL
  (ADR-043, item 2; constituicao, principio IV). Nem o ticket nem a URL vao a log.
- O ticket e conferido antes de aceitar a conexao. Recusado, o *handshake* recebe HTTP
  401, pela resposta de recusa do ASGI (`send_denial_response`), sem aceitar a conexao.
- O `ping` do aparelho e respondido com `pong` pelo proprio chat-api, sem consultar a
  Auth API nem o banco, e nao renova a sessao (pesquisa R2).
- `confirmDelivery` (SPEC-025, T029; ADR-062, item 1; decisao D1): grava a entrega da
  mensagem para o usuario da conexao, sem resposta. E tratada no mesmo laco do `ping`,
  uma de cada vez, com o banco fora do laco de eventos; a invalida e ignorada sem fechar
  a conexao.
- `presence.subscribe` (SPEC-027; ADR-062, item 1): troca a assinatura de presenca da
  conexao e envia o estado inicial em `presence.updated`. A invalida e ignorada, sem
  resposta. A presenca grava a conexao na abertura e a poe em carencia sempre no fim do
  laco, inclusive quando o registro ja fechou o socket.
- Cada conexao recebe um identificador de correlacao proprio, usado nos logs dela.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import contextlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Any

import anyio
from fastapi import APIRouter, Depends, Request, Response, WebSocket, status
from fastapi.responses import JSONResponse
from sura_common.responses import SuccessResponse, build_success_response
from sura_common.tracing import generate_correlation_id

from chat_api.api.dependencies import (
    get_access_token,
    get_principal,
    get_realtime_connection_service,
    get_receipt_service,
)
from chat_api.api.errors import (
    AUTH_ACCESS_TOKEN_FAILED_CODE,
    AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
    SERVICE_UNAVAILABLE_CODE,
    SERVICE_UNAVAILABLE_MESSAGE,
    error_response,
)
from chat_api.api.realtime_runtime import RealtimeRuntime
from chat_api.api.schemas.messages import pong_event, present_ticket
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.ports.permission_resolver import AccessTokenRejectedError
from chat_api.application.ports.realtime import RealtimeConnection
from chat_api.application.realtime_connection_service import RealtimeConnectionService
from chat_api.application.receipt_service import ReceiptService
from chat_api.domain.permissions import RESTRICTED_PROFILES_CONTACT, Principal
from chat_api.domain.presence import SUBSCRIBE_ACTION, parse_subscription

router = APIRouter(prefix="/api/v1/chat", tags=["Mensagens"])

ServiceDep = Annotated[RealtimeConnectionService, Depends(get_realtime_connection_service)]
ReceiptServiceDep = Annotated[ReceiptService, Depends(get_receipt_service)]
# `messageId` de `confirmDelivery` no Contrato WebSocket do Chat.
MESSAGE_ID_MAX_LENGTH = 64
# Codigo de fechamento sem a extensao de recusa do ASGI: violacao de politica (RFC 6455).
CLOSE_POLICY_VIOLATION = 1008
CLIENT_CLOSED = "clientClosed"
INVALID_TICKET = "invalidTicket"
UNAVAILABLE = "unavailable"


@dataclass(frozen=True, slots=True)
class SessionClaims:
    session_id: str
    expires_at: datetime


@router.post(
    "/realtime/tickets",
    operation_id="createRealtimeTicket",
    status_code=status.HTTP_201_CREATED,
)
def create_realtime_ticket(
    request: Request,
    response: Response,
    principal: Annotated[Principal, Depends(get_principal)],
    access_token: Annotated[str, Depends(get_access_token)],
    service: ServiceDep,
) -> SuccessResponse:
    """Ticket de uso unico, valido por 60 segundos, para abrir a conexao (ADR-043)."""

    validate_query(NoQuery, request)
    claims = session_claims(access_token)
    if claims is None or principal.user_id is None:
        raise AccessTokenRejectedError
    view = service.issue_ticket(
        principal.user_id,
        claims.session_id,
        claims.expires_at,
        # SPEC-027 (ADR-062, item 2): a concessao com escopo nao conta (falha fechada).
        principal.has_unrestricted(RESTRICTED_PROFILES_CONTACT),
    )
    response.headers["Cache-Control"] = "no-store"
    return build_success_response(present_ticket(view))


@router.websocket("/realtime")
async def realtime_connection(
    websocket: WebSocket, service: ServiceDep, receipts: ReceiptServiceDep
) -> None:
    correlation_id = generate_correlation_id()
    runtime: RealtimeRuntime | None = getattr(websocket.app.state, "realtime", None)
    if runtime is None:
        await _deny(
            websocket,
            error_response(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                SERVICE_UNAVAILABLE_CODE,
                SERVICE_UNAVAILABLE_MESSAGE,
            ),
        )
        return

    ticket = websocket.query_params.get("ticket", "")
    try:
        grant = await asyncio.to_thread(service.open_connection, ticket)
    except Exception:  # noqa: BLE001 - banco fora do ar: recusa sem detalhe
        runtime.log.connection_refused(correlation_id=correlation_id, reason=UNAVAILABLE)
        await _deny(
            websocket,
            error_response(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                SERVICE_UNAVAILABLE_CODE,
                SERVICE_UNAVAILABLE_MESSAGE,
            ),
        )
        return
    if grant is None:
        runtime.log.connection_refused(correlation_id=correlation_id, reason=INVALID_TICKET)
        await _deny(
            websocket,
            error_response(
                status.HTTP_401_UNAUTHORIZED,
                AUTH_ACCESS_TOKEN_FAILED_CODE,
                AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
            ),
        )
        return

    await websocket.accept()
    connection = RealtimeConnection(
        connection_id=str(uuid.uuid4()),
        user_id=grant.user_id,
        session_id=grant.session_id,
        expires_at=grant.connection_expires_at,
        socket=websocket,
        correlation_id=correlation_id,
        # SPEC-027 (ADR-062, item 2): a permissao de quem recebe vem do ticket.
        can_contact_restricted=grant.can_contact_restricted,
    )
    runtime.registry.register(connection)
    runtime.log.connection_opened(
        correlation_id=correlation_id, connection_id=connection.connection_id
    )
    try:
        await _presence_step(runtime, "open", runtime.presence.connection_opened, connection)
        # O socket pode ser fechado pelo registro (prazo, inativacao) ou pela rede.
        with contextlib.suppress(Exception):
            while True:
                message = await websocket.receive()
                if message["type"] == "websocket.disconnect":
                    break
                payload = _client_payload(message.get("text"))
                action, message_id = _client_message(payload)
                if action == "ping":
                    await websocket.send_json(pong_event())
                elif action == "confirmDelivery" and message_id is not None:
                    await asyncio.to_thread(
                        receipts.confirm_delivery, connection.user_id, message_id, correlation_id
                    )
                elif action == SUBSCRIBE_ACTION and payload is not None:
                    user_ids = parse_subscription(payload)
                    if user_ids is not None:
                        await runtime.presence.subscribe(connection, user_ids)
    finally:
        # Sempre, mesmo se o registro ja fechou o socket (prazo, envio, inativacao): a
        # carencia e idempotente e nao depende de `is_registered` (SPEC-027, T027).
        # Protegido do cancelamento da tarefa (desligamento do servidor, cliente de teste):
        # sem isso, a linha ficaria aberta ate vencer e a conexao, no registro.
        with anyio.CancelScope(shield=True):
            await _presence_step(
                runtime, "close", runtime.presence.connection_closed, connection
            )
        # Se o registro ja a fechou (prazo, inativacao, falha), o log ja foi feito.
        if runtime.registry.is_registered(connection):
            runtime.registry.unregister(connection)
            runtime.log.connection_closed(
                correlation_id=correlation_id,
                connection_id=connection.connection_id,
                reason=CLIENT_CLOSED,
            )


def session_claims(access_token: str) -> SessionClaims | None:
    """Le `sessionId` e `exp` do access token, sem conferir a assinatura.

    O token acabou de ser aceito pela Auth API em `get_principal`, que e quem o valida.
    Sem uma das claims, ou com o prazo ja vencido, o pedido e recusado com 401.
    """

    parts = access_token.split(".")
    if len(parts) != 3:
        return None
    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        claims = json.loads(base64.urlsafe_b64decode(payload))
    except (binascii.Error, ValueError):
        return None
    if not isinstance(claims, dict):
        return None
    session_id = claims.get("sessionId")
    exp = claims.get("exp")
    if not isinstance(session_id, str) or not session_id:
        return None
    if isinstance(exp, bool) or not isinstance(exp, int | float):
        return None
    expires_at = datetime.fromtimestamp(exp, UTC)
    if expires_at <= datetime.now(UTC):
        return None
    return SessionClaims(session_id=session_id, expires_at=expires_at)


async def _presence_step(
    runtime: RealtimeRuntime, step: str, function: Any, connection: RealtimeConnection
) -> None:
    """A presenca nunca derruba a conexao: a falha do banco fica no log (pesquisa R2)."""

    try:
        await asyncio.to_thread(function, connection)
    except Exception as exc:  # noqa: BLE001
        runtime.log.presence_failure(step=step, error_type=type(exc).__name__)


def _client_payload(text: Any) -> dict[str, Any] | None:
    """A mensagem do aparelho como objeto JSON; `None` quando nao e."""

    if not isinstance(text, str):
        return None
    try:
        payload = json.loads(text)
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def _client_message(payload: dict[str, Any] | None) -> tuple[str | None, str | None]:
    """A `action` da mensagem do aparelho e, em `confirmDelivery`, o `messageId` valido.

    Mensagem que nao e objeto JSON, sem `action` ou com `messageId` fora do contrato vira
    `(None, None)` ou `("confirmDelivery", None)`, e e ignorada.
    """

    if payload is None or not isinstance(payload.get("action"), str):
        return None, None
    message_id = payload.get("messageId")
    valid_id = (
        message_id
        if isinstance(message_id, str) and 0 < len(message_id) <= MESSAGE_ID_MAX_LENGTH
        else None
    )
    return payload["action"], valid_id


async def _deny(websocket: WebSocket, response: JSONResponse) -> None:
    """Recusa o *handshake* com a resposta HTTP; sem a extensao, fecha com 1008."""

    if "websocket.http.response" in websocket.scope.get("extensions", {}):
        await websocket.send_denial_response(response)
    else:
        await websocket.close(code=CLOSE_POLICY_VIOLATION)
