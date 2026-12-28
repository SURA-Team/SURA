from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from auth_api.application.auth_service import (
    AUTH_REFRESH_FAILED_CODE,
    AuthService,
)
from auth_api.domain.user import User, UserStatus
from auth_api.settings import AuthSettings


@dataclass
class CapturingUserRepository:
    # Armazena usuarios simulados por e-mail para exercitar o fluxo de login.
    UserByEmail: dict[str, User] = field(default_factory=dict)
    # Registra os e-mails consultados para verificar se o fluxo buscou usuario quando esperado.
    RequestedEmails: list[str] = field(default_factory=list)
    # Registra os identificadores consultados: a renovacao confere a situacao atual (RN-AUTH-03).
    RequestedIds: list[str] = field(default_factory=list)

    def get_by_email(self, email: str, *, correlation_id: str | None = None) -> User | None:
        self.RequestedEmails.append(email)
        return self.UserByEmail.get(email)

    def get_by_id(self, user_id: str, *, correlation_id: str | None = None) -> User | None:
        self.RequestedIds.append(user_id)
        return next((user for user in self.UserByEmail.values() if user.user_id == user_id), None)


@dataclass
class CapturingPasswordService:
    # Controla o resultado da verificacao de senha sem depender de hash real.
    VerificationResult: bool = True
    # Registra as chamadas para garantir que o refresh nao exige senha novamente.
    VerifyPasswordCalls: list[tuple[str, str]] = field(default_factory=list)

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        self.VerifyPasswordCalls.append((plain_password, stored_password_hash))
        return self.VerificationResult


@dataclass
class StubTokenService:
    # Define os valores retornados pelos tokens emitidos durante os testes.
    AccessTokenToReturn: str = "access-token-001"
    RefreshTokenToReturn: str = "refresh-token-001"
    # Simula o usuario associado a cada refresh token validado.
    UsersByRefreshToken: dict[str, User | None] = field(default_factory=dict)
    # Permite simular tokens malformados ou manipulados com excecao controlada.
    TokensThatRaiseValueError: set[str] = field(default_factory=set)
    # Registra para quais usuarios novos access tokens foram emitidos.
    GeneratedAccessTokensForUsers: list[User] = field(default_factory=list)
    # Registra para quais usuarios novos refresh tokens foram emitidos.
    GeneratedRefreshTokensForUsers: list[User] = field(default_factory=list)
    # Registra os tokens validados durante o fluxo de renovacao.
    ValidatedRefreshTokens: list[str] = field(default_factory=list)

    def generate_access_token(self, user: User) -> str:
        self.GeneratedAccessTokensForUsers.append(user)
        return self.AccessTokenToReturn

    def generate_refresh_token(self, user: User) -> str:
        self.GeneratedRefreshTokensForUsers.append(user)
        return self.RefreshTokenToReturn

    def validate_refresh_token(self, refresh_token: str) -> User | None:
        self.ValidatedRefreshTokens.append(refresh_token)

        if refresh_token in self.TokensThatRaiseValueError:
            raise ValueError("Refresh token malformado.")

        return self.UsersByRefreshToken.get(refresh_token)


def CriarUsuario(
    *,
    UserId: str = "user-001",
    Email: str = "alice@example.com",
    Status: UserStatus = UserStatus.ACTIVE,
) -> User:
    # Centraliza a criacao do usuario de teste para manter os cenarios consistentes.
    return User(
        user_id=UserId,
        email=Email,
        password_hash="hashed-password",
        status=Status,
        roles=("operador",),
    )


def test_LoginGeraRefreshTokenAposAutenticacaoValida() -> None:
    # Garante que o login bem-sucedido entrega refresh token no payload de autenticacao.
    usuario = CriarUsuario()
    repositorio = CapturingUserRepository(UserByEmail={usuario.email: usuario})
    servico_de_senha = CapturingPasswordService(VerificationResult=True)
    servico_de_token = StubTokenService(
        AccessTokenToReturn="access-token-login",
        RefreshTokenToReturn="refresh-token-login",
    )
    auth_service = AuthService(repositorio, servico_de_senha, servico_de_token)

    response = auth_service.login(usuario.email, "senha-segura")

    assert response["success"] is True
    assert response["data"]["access_token"] == "access-token-login"
    assert response["data"]["refresh_token"] == "refresh-token-login"
    assert response["data"]["token_type"] == "Bearer"
    assert response["data"]["user"]["id"] == usuario.user_id
    assert servico_de_token.GeneratedRefreshTokensForUsers == [usuario]


def test_LoginUsaExpiresInDaConfiguracaoCentral() -> None:
    usuario = CriarUsuario()
    repositorio = CapturingUserRepository(UserByEmail={usuario.email: usuario})
    servico_de_token = StubTokenService()
    auth_service = AuthService(
        repositorio,
        CapturingPasswordService(),
        servico_de_token,
        settings=AuthSettings(access_token_ttl_seconds=901),
    )

    response = auth_service.login(usuario.email, "senha-segura")

    assert response["success"] is True
    assert response["data"]["expires_in"] == 901


def test_LoginRetornaRefreshTokenDiferenteDoAccessToken() -> None:
    # Garante que access token e refresh token nao reutilizam o mesmo valor.
    usuario = CriarUsuario()
    repositorio = CapturingUserRepository(UserByEmail={usuario.email: usuario})
    servico_de_senha = CapturingPasswordService(VerificationResult=True)
    servico_de_token = StubTokenService(
        AccessTokenToReturn="access-token-login",
        RefreshTokenToReturn="refresh-token-login",
    )
    auth_service = AuthService(repositorio, servico_de_senha, servico_de_token)

    response = auth_service.login(usuario.email, "senha-segura")

    assert response["success"] is True
    assert response["data"]["refresh_token"] != response["data"]["access_token"]


def test_RenovacaoComRefreshTokenValidoNaoExigeCredenciaisDoUsuarioNovamente() -> None:
    # Garante que a renovacao depende apenas do refresh token valido.
    usuario = CriarUsuario()
    repositorio = CapturingUserRepository(UserByEmail={usuario.email: usuario})
    servico_de_senha = CapturingPasswordService(VerificationResult=True)
    servico_de_token = StubTokenService(
        AccessTokenToReturn="novo-access-token",
        RefreshTokenToReturn="novo-refresh-token",
        UsersByRefreshToken={"refresh-token-valido": usuario},
    )
    auth_service = AuthService(repositorio, servico_de_senha, servico_de_token)

    response = auth_service.refresh("refresh-token-valido")

    assert response["success"] is True
    assert response["data"]["access_token"] == "novo-access-token"
    assert response["data"]["refresh_token"] == "novo-refresh-token"
    assert repositorio.RequestedEmails == []
    assert servico_de_senha.VerifyPasswordCalls == []
    assert servico_de_token.ValidatedRefreshTokens == ["refresh-token-valido"]


def test_RenovacaoComRefreshTokenValidoRetornaRefreshTokenGeradoPeloServico() -> None:
    # Garante que o AuthService devolve o refresh token produzido pela dependencia de tokens.
    usuario = CriarUsuario()
    servico_de_token = StubTokenService(
        AccessTokenToReturn="novo-access-token",
        RefreshTokenToReturn="novo-refresh-token",
        UsersByRefreshToken={"refresh-token-valido": usuario},
    )
    auth_service = AuthService(
        CapturingUserRepository(UserByEmail={usuario.email: usuario}),
        CapturingPasswordService(),
        servico_de_token,
    )

    response = auth_service.refresh("refresh-token-valido")

    assert response["success"] is True
    assert response["data"]["access_token"] == "novo-access-token"
    assert response["data"]["refresh_token"] == "novo-refresh-token"


def test_RenovacaoComRefreshTokenValidoGeraNovoAccessTokenCorretamente() -> None:
    # Garante que a renovacao volta a emitir access token para o usuario validado.
    usuario = CriarUsuario()
    servico_de_token = StubTokenService(
        AccessTokenToReturn="novo-access-token",
        RefreshTokenToReturn="refresh-token-rotacionado-ou-mantido",
        UsersByRefreshToken={"refresh-token-valido": usuario},
    )
    auth_service = AuthService(
        CapturingUserRepository(UserByEmail={usuario.email: usuario}),
        CapturingPasswordService(),
        servico_de_token,
    )

    response = auth_service.refresh("refresh-token-valido")

    assert response["success"] is True
    assert response["data"]["access_token"] == "novo-access-token"
    assert servico_de_token.GeneratedAccessTokensForUsers == [usuario]


@pytest.mark.parametrize(
    ("RefreshToken", "UsuarioRetornado", "DeveGerarValueError"),
    [
        ("refresh-token-inexistente", None, False),
        ("refresh-token-expirado", None, False),
        ("refresh-token-revogado", None, False),
        ("refresh-token-malformado", None, True),
        ("refresh-token-manipulado", None, True),
    ],
)
def test_RenovacaoRejeitaRefreshTokenInvalidoExpiradoRevogadoOuMalformado(
    RefreshToken: str,
    UsuarioRetornado: User | None,
    DeveGerarValueError: bool,
) -> None:
    # Garante resposta neutra para falhas de refresh sem expor detalhes do motivo.
    servico_de_token = StubTokenService(
        UsersByRefreshToken={RefreshToken: UsuarioRetornado},
        TokensThatRaiseValueError={RefreshToken} if DeveGerarValueError else set(),
    )
    auth_service = AuthService(
        CapturingUserRepository(),
        CapturingPasswordService(),
        servico_de_token,
    )

    response = auth_service.refresh(RefreshToken)

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_REFRESH_FAILED_CODE
    assert servico_de_token.GeneratedAccessTokensForUsers == []
    assert servico_de_token.GeneratedRefreshTokensForUsers == []


@pytest.mark.parametrize("Status", [UserStatus.INACTIVE, UserStatus.BLOCKED])
def test_RenovacaoFalhaQuandoASituacaoAtualDoUsuarioNaoEstaAtiva(Status: UserStatus) -> None:
    # A situacao vem da consulta atual, nao do token, que ainda diz ativo (RN-AUTH-03).
    usuario_no_token = CriarUsuario()
    usuario_atual = CriarUsuario(Status=Status)
    servico_de_token = StubTokenService(UsersByRefreshToken={"refresh-token-valido": usuario_no_token})
    auth_service = AuthService(
        CapturingUserRepository(UserByEmail={usuario_atual.email: usuario_atual}),
        CapturingPasswordService(),
        servico_de_token,
    )

    response = auth_service.refresh("refresh-token-valido")

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_REFRESH_FAILED_CODE
    assert servico_de_token.GeneratedAccessTokensForUsers == []
    assert servico_de_token.GeneratedRefreshTokensForUsers == []


def test_RenovacaoPermiteUsuarioAtivoVinculadoAoRefreshTokenValido() -> None:
    # Garante que usuario ativo vinculado ao refresh token pode renovar a sessao.
    usuario = CriarUsuario(Status=UserStatus.ACTIVE)
    servico_de_token = StubTokenService(
        AccessTokenToReturn="access-token-ativo",
        RefreshTokenToReturn="refresh-token-valido",
        UsersByRefreshToken={"refresh-token-valido": usuario},
    )
    auth_service = AuthService(
        CapturingUserRepository(UserByEmail={usuario.email: usuario}),
        CapturingPasswordService(),
        servico_de_token,
    )

    response = auth_service.refresh("refresh-token-valido")

    assert response["success"] is True
    assert response["data"]["access_token"] == "access-token-ativo"
    assert servico_de_token.GeneratedAccessTokensForUsers == [usuario]
