from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User
from auth_api.settings import AuthSettings


@dataclass
class InMemoryRefreshTokenRepository:
    # Mantem em memoria os registros persistidos para validacao do contrato esperado.
    SavedRecords: list[dict[str, Any]] = field(default_factory=list)
    RevokedTokenValues: set[str] = field(default_factory=set)

    def save(self, record: dict[str, Any]) -> None:
        self.SavedRecords.append(record)


def CriarUsuario(
    *,
    UserId: str = "user-001",
    Email: str = "alice@example.com",
) -> User:
    # Centraliza a criacao do usuario usado nos cenarios do servico de token.
    return User(
        user_id=UserId,
        email=Email,
        password_hash="hashed-password",
        roles=("OPERADOR",),
    )


def LerCampo(Registro: dict[str, Any], *Nomes: str) -> Any:
    # Aceita variacoes de nomes para expressar o contrato sem fixar a implementacao antes da hora.
    for nome in Nomes:
        if nome in Registro:
            return Registro[nome]

    raise AssertionError(f"Nenhum dos campos esperados foi encontrado: {Nomes!r}")


def DecodificarPayloadJwt(Token: str) -> dict[str, Any]:
    payload_segment = Token.split(".")[1]
    padded_payload_segment = payload_segment + "=" * (-len(payload_segment) % 4)
    payload_bytes = base64.urlsafe_b64decode(padded_payload_segment.encode("utf-8"))
    payload = json.loads(payload_bytes.decode("utf-8"))

    assert isinstance(payload, dict)

    return payload


def test_JwtTokenServiceUsaTtlsDaConfiguracaoCentral() -> None:
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService(
        settings=AuthSettings(
            access_token_ttl_seconds=60,
            refresh_token_ttl_seconds=120,
        ),
        refresh_token_repository=repositorio,
    )

    access_token = token_service.generate_access_token(usuario, issued_at=instante_de_emissao)
    token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    access_payload = DecodificarPayloadJwt(access_token)
    registro = repositorio.SavedRecords[0]

    assert access_payload["exp"] - access_payload["iat"] == 60
    assert LerCampo(registro, "expiresAt", "expires_at") == instante_de_emissao + timedelta(seconds=120)


def test_JwtTokenServiceUsaRefreshSecretSeparadoDoJwtSecret() -> None:
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    settings = AuthSettings(jwt_secret="jwt-secret", refresh_secret="refresh-secret")
    token_service = JwtTokenService(
        settings=settings,
        refresh_token_repository=repositorio,
    )
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )

    token_service_com_outro_refresh_secret = JwtTokenService(
        settings=AuthSettings(jwt_secret="jwt-secret", refresh_secret="outro-refresh-secret"),
        refresh_token_repository=repositorio,
    )
    token_service_com_mesmo_refresh_secret = JwtTokenService(
        settings=settings,
        refresh_token_repository=repositorio,
    )

    assert (
        token_service_com_outro_refresh_secret.validate_refresh_token(
            refresh_token,
            user_id=usuario.user_id,
            session_id="session-001",
        )
        is None
    )
    assert (
        token_service_com_mesmo_refresh_secret.validate_refresh_token(
            refresh_token,
            user_id=usuario.user_id,
            session_id="session-001",
        )
        is not None
    )


def test_GenerateRefreshTokenPersisteRegistroComIdentificadorProprioUsuarioESessao() -> None:
    # Garante que o refresh token tenha identidade propria e seja persistido com vinculos minimos.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )

    access_token = token_service.generate_access_token(usuario, issued_at=instante_de_emissao)
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    assert refresh_token
    assert refresh_token != access_token
    assert len(repositorio.SavedRecords) == 1

    registro = repositorio.SavedRecords[0]

    assert LerCampo(registro, "refreshTokenId", "refresh_token_id", "tokenId", "token_id")
    assert LerCampo(registro, "userId", "user_id") == usuario.user_id
    assert LerCampo(registro, "sessionId", "session_id") == "session-001"
    assert LerCampo(registro, "issuedAt", "issued_at") == instante_de_emissao
    assert LerCampo(registro, "expiresAt", "expires_at") == instante_de_emissao + timedelta(days=1)
    assert LerCampo(registro, "tokenHash", "token_hash")
    assert refresh_token not in registro.values()


def test_GenerateRefreshTokenConfiguraExpiracaoDeUmDia() -> None:
    # Garante que a persistencia respeite a validade documentada de um dia.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )

    token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    registro = repositorio.SavedRecords[0]
    instante_de_expiracao = LerCampo(registro, "expiresAt", "expires_at")

    assert instante_de_expiracao - instante_de_emissao == timedelta(days=1)


def test_ValidateRefreshTokenExpiradoNaoPermiteRenovarAccessToken() -> None:
    # Garante que token expirado nao seja aceito para renovacao.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
        session_id="session-001",
        current_time=instante_de_emissao + timedelta(days=1, seconds=1),
    )

    assert usuario_validado is None


def test_ValidateRefreshTokenNoInstanteExatoDoVencimentoPermiteRenovarAccessToken() -> None:
    # Garante que o refresh token ainda seja valido exatamente ao completar um dia.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
        session_id="session-001",
        current_time=instante_de_emissao + timedelta(days=1),
    )

    assert usuario_validado is not None
    assert usuario_validado.user_id == usuario.user_id


def test_ValidateRefreshTokenRejeitaUsoCruzadoEntreUsuarios() -> None:
    # Garante que o token nao possa ser reaproveitado por outro usuario.
    usuario = CriarUsuario(UserId="user-001", Email="alice@example.com")
    outro_usuario = CriarUsuario(UserId="user-002", Email="bob@example.com")
    repositorio = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=outro_usuario.user_id,
        session_id="session-001",
    )

    assert usuario_validado is None


def test_ValidateRefreshTokenRejeitaUsoCruzadoEntreSessoes() -> None:
    # Garante que o token nao seja aceito fora da sessao vinculada.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
        session_id="session-002",
    )

    assert usuario_validado is None


def test_ValidateRefreshTokenRejeitaContextoDeAcessoIncompativel() -> None:
    # Garante que contextos de acesso divergentes sejam tratados como uso invalido.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        access_context="web",
    )

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
        session_id="session-001",
        access_context="mobile",
    )

    assert usuario_validado is None


def test_ValidateRefreshTokenRejeitaTokenInexistenteRevogadoOuManipulado() -> None:
    # Garante rejeicao para tokens nao localizados ou adulterados.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )

    assert (
        token_service.validate_refresh_token(
            refresh_token="refresh-token-inexistente",
            user_id=usuario.user_id,
            session_id="session-001",
        )
        is None
    )
    assert (
        token_service.validate_refresh_token(
            refresh_token=f"{refresh_token}manipulado",
            user_id=usuario.user_id,
            session_id="session-001",
        )
        is None
    )


def test_ValidateRefreshTokenRevogadoPorStatusNaoPermiteRenovarAccessToken() -> None:
    # Garante que refresh token marcado como revogado seja rejeitado.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )
    repositorio.SavedRecords[0]["status"] = "REVOKED"

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
        session_id="session-001",
    )

    assert usuario_validado is None


def test_ValidateRefreshTokenRevogadoPorDataNaoPermiteRenovacaoPosterior() -> None:
    # Garante que token revogado por comprometimento nao possa ser reutilizado depois.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    primeiro_uso = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
        session_id="session-001",
        current_time=instante_de_emissao + timedelta(minutes=10),
    )
    repositorio.SavedRecords[0]["revokedAt"] = instante_de_emissao + timedelta(minutes=15)
    uso_posterior = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
        session_id="session-001",
        current_time=instante_de_emissao + timedelta(minutes=20),
    )

    assert primeiro_uso is not None
    assert uso_posterior is None


def test_GenerateRefreshTokenAposValidacaoGeraNovoTokenComRotacaoHabilitada() -> None:
    # Garante que a configuracao padrao nao reutiliza refresh token ja validado.
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio,
    )
    refresh_token_original = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token_original,
        user_id=usuario.user_id,
        session_id="session-001",
        current_time=instante_de_emissao + timedelta(minutes=30),
    )

    assert usuario_validado is not None

    refresh_token_da_renovacao = token_service.generate_refresh_token(
        user=usuario_validado,
        session_id="session-001",
        issued_at=instante_de_emissao + timedelta(minutes=30),
    )

    assert refresh_token_da_renovacao != refresh_token_original
    assert len(repositorio.SavedRecords) == 2
