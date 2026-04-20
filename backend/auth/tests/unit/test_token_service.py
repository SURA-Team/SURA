"""Testes unitarios do servico de geracao de access token.

Estes testes protegem a emissao de JWT usada pelo RF-A02. O foco permanece no
contrato tecnico do token: estrutura, claims obrigatorias, expiracao e falha
segura quando o algoritmo configurado nao e suportado.
"""

from __future__ import annotations

import base64
import json
from datetime import UTC, datetime, timedelta

import pytest

from backend.auth.domain.entities import User
from backend.auth.infrastructure.security import JwtTokenService


def build_user() -> User:
    """Cria um usuario minimo para os cenarios de emissao de token."""

    # O helper mantem os testes focados no contrato do JWT, sem ruido de setup.
    return User(
        user_id="user-001",
        email="user@sura.com",
        password_hash="stored-password-hash",
        roles=("ADMIN", "GESTOR"),
    )


def decode_segment(segment: str) -> dict[str, object]:
    """Decodifica um segmento base64url do JWT para dicionario Python."""

    # O JWT remove o padding do base64url, entao o helper recompõe esse sufixo.
    padding = "=" * (-len(segment) % 4)
    raw_bytes = base64.urlsafe_b64decode(f"{segment}{padding}".encode("utf-8"))
    return json.loads(raw_bytes.decode("utf-8"))


class TestJwtTokenService:
    """Agrupa os testes do contrato tecnico do JwtTokenService."""

    def test_generate_access_token_returns_a_valid_jwt_structure(self) -> None:
        # Este teste garante que o servico devolva um JWT bem formado com os
        # tres segmentos esperados: header, payload e assinatura.
        token_service = JwtTokenService(secret_key="sura-secret")

        # Gera um token usando um usuario valido do dominio.
        token = token_service.generate_access_token(build_user())

        # A estrutura minima de um JWT valido possui tres partes separadas por ponto.
        segments = token.split(".")
        assert len(segments) == 3
        assert all(segment for segment in segments)

        # Header e payload devem ser decodificaveis em JSON.
        header = decode_segment(segments[0])
        payload = decode_segment(segments[1])

        assert header["typ"] == "JWT"
        assert payload["sub"] == "user-001"

    def test_generate_access_token_contains_user_id_in_sub_claim(self) -> None:
        # Este teste garante que o identificador do usuario autenticado seja
        # exposto na claim sub, usada como referencia principal do sujeito.
        token_service = JwtTokenService(secret_key="sura-secret")
        user = build_user()

        # Gera o token e extrai apenas o payload para validar a claim sub.
        token = token_service.generate_access_token(user)
        payload = decode_segment(token.split(".")[1])

        # O subject do JWT deve refletir exatamente o user_id do dominio.
        assert payload["sub"] == user.user_id

    def test_generate_access_token_contains_roles_claim(self) -> None:
        # Este teste garante que os papeis do usuario sejam transportados no
        # token para suportar as decisoes de autorizacao nas camadas seguintes.
        token_service = JwtTokenService(secret_key="sura-secret")
        user = build_user()

        # Gera o token e inspeciona o payload emitido pelo servico.
        token = token_service.generate_access_token(user)
        payload = decode_segment(token.split(".")[1])

        # A claim roles deve preservar os papeis do usuario no formato de lista.
        assert payload["roles"] == ["ADMIN", "GESTOR"]

    def test_generate_access_token_contains_iat_and_exp_claims(self) -> None:
        # Este teste garante que o token traga as claims temporais minimas para
        # validacao de emissao e expiracao em qualquer consumidor do JWT.
        token_service = JwtTokenService(secret_key="sura-secret")
        issued_at = datetime(2026, 4, 20, 12, 0, tzinfo=UTC)

        # Gera o token com data fixa para validar iat e exp de forma deterministica.
        token = token_service.generate_access_token(build_user(), issued_at=issued_at)
        payload = decode_segment(token.split(".")[1])

        # O payload deve conter as duas claims temporais basicas do contrato.
        assert payload["iat"] == int(issued_at.timestamp())
        assert payload["exp"] == int((issued_at + timedelta(minutes=15)).timestamp())

    def test_generate_access_token_respects_configured_expiration_time(self) -> None:
        # Este teste garante que a expiracao do JWT respeite o TTL configurado
        # no servico, sem ficar presa ao valor padrao de quinze minutos.
        token_service = JwtTokenService(
            secret_key="sura-secret",
            access_token_ttl_minutes=30,
        )
        issued_at = datetime(2026, 4, 20, 12, 0, tzinfo=UTC)

        # Gera o token com TTL customizado para validar o calculo da expiracao.
        token = token_service.generate_access_token(build_user(), issued_at=issued_at)
        payload = decode_segment(token.split(".")[1])

        # O exp deve refletir exatamente a configuracao customizada do servico.
        assert payload["exp"] == int((issued_at + timedelta(minutes=30)).timestamp())

    def test_generate_access_token_raises_error_for_unsupported_algorithm(self) -> None:
        # Este teste garante que o servico falhe de forma explicita quando um
        # algoritmo nao suportado for configurado para a assinatura do JWT.
        token_service = JwtTokenService(
            secret_key="sura-secret",
            algorithm="RS256",
        )

        # A tentativa de gerar o token deve interromper o fluxo com erro claro.
        with pytest.raises(ValueError, match="HS256"):
            token_service.generate_access_token(build_user())
