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

import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from auth_api.api.dependencies import (
    ServiceSigningKeyLoader,
    get_service_signing_key_loader,
    get_signing_key_set,
)
from auth_api.api.validation import StrictQueryRoute
from auth_api.application.signing_keys import SigningKeyError, SigningKeySet

logger = logging.getLogger(__name__)

JWKS_PATH = "/.well-known/jwks.json"

router = APIRouter(tags=["keys"], route_class=StrictQueryRoute)


@router.get(JWKS_PATH)
def get_jwks(
    signing_keys: Annotated[SigningKeySet, Depends(get_signing_key_set)],
    load_service_signing_keys: Annotated[
        ServiceSigningKeyLoader, Depends(get_service_signing_key_loader)
    ],
) -> JSONResponse:
    """Devolve a uniao das chaves publicas do access token e do token de servico.

    Se a chave de servico falhar, publica so as chaves do access token: girar ou revogar a
    chave de servico nao pode afetar o access token (FR-004 da SPEC-004).
    """

    keys = [*signing_keys.to_jwks()["keys"], *_service_public_keys(load_service_signing_keys)]

    return JSONResponse({"keys": keys})


def _service_public_keys(load_service_signing_keys: ServiceSigningKeyLoader) -> list[dict[str, Any]]:
    try:
        return load_service_signing_keys().to_jwks()["keys"]
    except SigningKeyError as exc:
        # A mensagem do SigningKeyError nunca traz o material da chave.
        logger.error(
            "Chaves do token de servico indisponiveis; o JWK Set publica so as do access token.",
            extra={"reason": "serviceKeysUnavailable", "error": str(exc)},
        )
        return []
