"""Publicacao das chaves publicas do access token e do token de servico.

ADR-005 e TASK-AUTH-014 para o access token; ADR-031 e SPEC-004 para o token de servico, que
tem par proprio, com `kid` diferente.

Os demais servicos verificam o access token com estas chaves, sem segredo compartilhado.
Durante a janela de rotacao, a chave anterior continua publicada ao lado da vigente.

Operacao `getJwks` do contrato de Autenticacao e Acessos (rascunho em SURA-Team/docs-sura#245):
JWK Set da RFC 7517 sob /api/v1 (ADR-012), sem o envelope do `sura-common`, porque bibliotecas
de verificacao esperam esse formato. Nao e exposta no API Gateway. Decisao de Henrique Gravi de
2026-11-10 (TASK-AUTH-014).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from auth_api.api.dependencies import get_service_signing_key_set, get_signing_key_set
from auth_api.api.validation import StrictQueryRoute
from auth_api.application.signing_keys import SigningKeySet

JWKS_PATH = "/.well-known/jwks.json"

router = APIRouter(tags=["keys"], route_class=StrictQueryRoute)


@router.get(JWKS_PATH)
def get_jwks(
    signing_keys: Annotated[SigningKeySet, Depends(get_signing_key_set)],
    service_signing_keys: Annotated[SigningKeySet, Depends(get_service_signing_key_set)],
) -> JSONResponse:
    """Devolve a uniao das chaves publicas do access token e do token de servico."""

    keys = [*signing_keys.to_jwks()["keys"], *service_signing_keys.to_jwks()["keys"]]

    return JSONResponse({"keys": keys})
