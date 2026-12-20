"""Envelope de sucesso das operacoes que cancelam convites, com `effects` (SPEC-010, D19)."""

from __future__ import annotations

from typing import Any, TypedDict

from sura_common.responses import SuccessResponse, build_success_response


class CompletedOperationEffects(TypedDict):
    """`CompletedOperationEffects` do contrato."""

    cancelledInvitationsCount: int


class CompletedOperationResponse(SuccessResponse):
    """`SuccessResponse` com `effects` ao lado de `data`.

    Declarado na rota: o FastAPI retira da resposta o campo que o tipo de retorno nao tem.
    """

    effects: CompletedOperationEffects


def build_completed_operation_response(
    data: dict[str, Any], cancelled_invitations_count: int
) -> CompletedOperationResponse:
    """Envelope padrao mais `effects`, sempre enviado, inclusive com zero."""

    return {
        **build_success_response(data),
        "effects": {"cancelledInvitationsCount": cancelled_invitations_count},
    }
