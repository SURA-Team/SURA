"""Publicacao da chave publica do access token (ADR-005, TASK-AUTH-014).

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

from auth_api.api.dependencies import get_signing_key_set
from auth_api.api.validation import StrictQueryRoute
from auth_api.application.signing_keys import SigningKeySet

JWKS_PATH = "/.well-known/jwks.json"

router = APIRouter(tags=["keys"], route_class=StrictQueryRoute)


@router.get(JWKS_PATH)
def get_jwks(
    signing_keys: Annotated[SigningKeySet, Depends(get_signing_key_set)],
) -> JSONResponse:
    """Devolve as chaves publicas aceitas na verificacao do access token."""

    return JSONResponse(signing_keys.to_jwks())
