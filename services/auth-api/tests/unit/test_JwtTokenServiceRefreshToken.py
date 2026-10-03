from __future__ import annotations

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from auth_api.application.token_service import JwtTokenService
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.user import User
from auth_api.infrastructure.repositories import (
    InMemoryRefreshTokenRepository as DomainRefreshTokenRepository,
)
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


def DecodificarPayloadRefreshToken(Token: str) -> dict[str, Any]:
    payload_segment = Token.split(".")[0]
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
    assert LerCampo(registro, "expiresAt", "expires_at") == instante_de_emissao + timedelta(days=7)
    assert LerCampo(registro, "tokenHash", "token_hash")
    assert refresh_token not in registro.values()


def test_GenerateRefreshTokenConfiguraExpiracaoDeSeteDias() -> None:
    # Garante que a persistencia respeite a validade de 7 dias do ADR-005 (TASK-AUTH-016).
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

    assert instante_de_expiracao - instante_de_emissao == timedelta(days=7)


def test_GenerateRefreshTokenIncluiClaimsDeSessaoTokenIdUsuarioETipo() -> None:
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

    payload = DecodificarPayloadRefreshToken(refresh_token)

    assert payload["token_id"]
    assert payload["user_id"] == usuario.user_id
    assert payload["session_id"] == "session-001"
    assert payload["token_type"] == "refresh"
    assert payload["exp"] - payload["iat"] == 604800


def test_ValidateRefreshTokenUsaRefreshSecretENaoJwtSecret() -> None:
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

    servico_com_refresh_errado = JwtTokenService(
        settings=AuthSettings(jwt_secret="jwt-secret", refresh_secret="refresh-errado"),
        refresh_token_repository=repositorio,
    )
    servico_com_jwt_errado = JwtTokenService(
        settings=AuthSettings(jwt_secret="jwt-errado", refresh_secret="refresh-secret"),
        refresh_token_repository=repositorio,
    )

    assert (
        servico_com_refresh_errado.validate_refresh_token(
            refresh_token,
            user_id=usuario.user_id,
            session_id="session-001",
        )
        is None
    )
    assert (
        servico_com_jwt_errado.validate_refresh_token(
            refresh_token,
            user_id=usuario.user_id,
            session_id="session-001",
        )
        is not None
    )


def test_HashRefreshTokenGeraValorPersistivelSemTokenBruto() -> None:
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(refresh_token_repository=repositorio)
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )

    token_hash = token_service.hash_refresh_token(refresh_token)
    registro = repositorio.SavedRecords[0]

    assert LerCampo(registro, "tokenHash", "token_hash") == token_hash
    assert refresh_token not in registro.values()


def test_GenerateRefreshTokenPersisteEntidadeDeDominioQuandoRepositorioSuportaHash() -> None:
    usuario = CriarUsuario()
    repositorio = DomainRefreshTokenRepository()
    token_service = JwtTokenService(refresh_token_repository=repositorio)

    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )

    token_hash = token_service.hash_refresh_token(refresh_token)
    registro = repositorio.find_by_hash(token_hash)

    assert registro is not None
    assert registro.user_id == usuario.user_id
    assert registro.session_id == "session-001"
    assert registro.token_hash == token_hash
    assert registro.user_roles == usuario.roles
    assert refresh_token not in repr(registro)
    assert token_hash not in repr(registro)


def test_GenerateRefreshTokenComPersistFalseNaoSalvaNoRepositorio() -> None:
    # persist=False deve gerar um token assinado e valido sem nenhum efeito colateral de
    # persistencia - nem no repositorio legado baseado em dict, nem no repositorio de
    # dominio que suporta find_by_hash. Quem decide se/quando salvar e o chamador.
    usuario = CriarUsuario()
    repositorio_legado = InMemoryRefreshTokenRepository()
    repositorio_dominio = DomainRefreshTokenRepository()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)

    token_service_legado = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_repository=repositorio_legado,
    )
    token_service_dominio = JwtTokenService(refresh_token_repository=repositorio_dominio)

    refresh_token_legado = token_service_legado.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
        persist=False,
    )
    refresh_token_dominio = token_service_dominio.generate_refresh_token(
        user=usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
        persist=False,
    )

    assert refresh_token_legado
    assert refresh_token_dominio
    assert repositorio_legado.SavedRecords == []
    assert (
        repositorio_dominio.find_by_hash(
            token_service_dominio.hash_refresh_token(refresh_token_dominio)
        )
        is None
    )


def test_GenerateRefreshTokenEmSequenciaGeraTokensDiferentes() -> None:
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(refresh_token_repository=repositorio)

    primeiro_refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )
    segundo_refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )

    assert segundo_refresh_token != primeiro_refresh_token
    assert len(repositorio.SavedRecords) == 2


def test_GenerateRefreshTokenNaoReutilizaTokenValidadoMesmoComRotacaoDesabilitada() -> None:
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = JwtTokenService(
        settings=AuthSettings(refresh_rotation_enabled=False),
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
    refresh_token_da_renovacao = token_service.generate_refresh_token(
        user=usuario_validado or usuario,
        session_id="session-001",
        issued_at=instante_de_emissao + timedelta(minutes=30),
    )

    assert usuario_validado is not None
    assert refresh_token_da_renovacao != refresh_token_original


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
        current_time=instante_de_emissao + timedelta(days=7, seconds=1),
    )

    assert usuario_validado is None


def test_ValidateRefreshTokenNoInstanteExatoDoVencimentoPermiteRenovarAccessToken() -> None:
    # Garante que o refresh token ainda seja valido exatamente ao completar 7 dias.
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
        current_time=instante_de_emissao + timedelta(days=7),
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


@pytest.mark.parametrize("Status", ["REVOKED", "ROTATED", "REUSED", "EXPIRED"])
def test_ValidateRefreshTokenRejeitaStatusNaoAtivoNoRegistro(Status: str) -> None:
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
    repositorio.SavedRecords[0]["status"] = Status

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
        session_id="session-001",
    )

    assert usuario_validado is None


@pytest.mark.parametrize(
    ("Status", "Operacao"),
    [
        (RefreshTokenStatus.REVOKED, "revoked"),
        (RefreshTokenStatus.ROTATED, "rotated"),
        (RefreshTokenStatus.REUSED, "reused"),
    ],
)
def test_ValidateRefreshTokenRejeitaStatusNaoAtivoEmEntidadeDeDominio(
    Status: RefreshTokenStatus,
    Operacao: str,
) -> None:
    usuario = CriarUsuario()
    repositorio = DomainRefreshTokenRepository()
    now = datetime.now(UTC)
    token_service = JwtTokenService(refresh_token_repository=repositorio)
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )
    token_hash = token_service.hash_refresh_token(refresh_token)
    registro = repositorio.find_by_hash(token_hash)

    assert registro is not None

    # O estado e montado pela transicao do dominio e persistido com save(): as
    # operacoes de rotacao e reuse do repositorio foram substituidas pelas operacoes
    # atomicas (TASK-AUTH-015), que nao servem para montar um estado isolado.
    if Operacao == "revoked":
        registro.mark_revoked(revoked_at=now)
    elif Operacao == "rotated":
        registro.mark_rotated(replaced_by_token_id="rt-novo", rotated_at=now)
    else:
        registro.mark_reused(reused_at=now)

    repositorio.save(registro)

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
        session_id="session-001",
    )
    registro_atualizado = repositorio.find_by_hash(token_hash)

    assert registro_atualizado is not None
    assert registro_atualizado.status == Status
    assert usuario_validado is None


def test_ValidateRefreshTokenRejeitaUserIdDivergenteDoRegistroPersistido() -> None:
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(refresh_token_repository=repositorio)
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )
    repositorio.SavedRecords[0]["userId"] = "user-002"

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        session_id="session-001",
    )

    assert usuario_validado is None


def test_ValidateRefreshTokenRejeitaSessionIdDivergenteDoRegistroPersistido() -> None:
    usuario = CriarUsuario()
    repositorio = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(refresh_token_repository=repositorio)
    refresh_token = token_service.generate_refresh_token(
        user=usuario,
        session_id="session-001",
    )
    repositorio.SavedRecords[0]["sessionId"] = "session-002"

    usuario_validado = token_service.validate_refresh_token(
        refresh_token=refresh_token,
        user_id=usuario.user_id,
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


def test_HashRefreshTokenUsaHmacSha256ComPepper() -> None:
    # TASK-AUTH-016: somente o hash SHA-256 com pepper e persistido (ADR-005).
    refresh_token = "token-bruto-de-teste"
    token_service = JwtTokenService(
        secret_key="refresh-secret",
        refresh_token_pepper="pepper-a",
    )

    esperado = hmac.new(b"pepper-a", refresh_token.encode("utf-8"), hashlib.sha256).hexdigest()

    assert token_service.hash_refresh_token(refresh_token) == esperado
    assert token_service.hash_refresh_token(refresh_token) != hashlib.sha256(
        refresh_token.encode("utf-8")
    ).hexdigest()


def test_HashRefreshTokenMudaQuandoOPepperMuda() -> None:
    refresh_token = "token-bruto-de-teste"
    service_a = JwtTokenService(secret_key="refresh-secret", refresh_token_pepper="pepper-a")
    service_b = JwtTokenService(secret_key="refresh-secret", refresh_token_pepper="pepper-b")

    assert service_a.hash_refresh_token(refresh_token) != service_b.hash_refresh_token(refresh_token)
