"""Testes unitarios do fluxo de autenticacao do RF-A01.

Este arquivo cobre o caso feliz e os cenarios criticos de erro do login por
e-mail e senha. O foco permanece em regra de negocio: o repositório de usuario
e a emissao de tokens sao mockados, enquanto a verificacao de senha usa o
`PasswordService` real para exercitar o hash de ponta a ponta.
"""

from __future__ import annotations

from unittest.mock import Mock

from backend.auth.application.services import (
    AUTH_LOGIN_FAILED_CODE,
    AUTH_LOGIN_FAILED_MESSAGE,
    AuthService,
)
from backend.auth.domain.entities import User, UserStatus
from backend.auth.infrastructure.security import PasswordService


def build_active_user(password_service: PasswordService) -> User:
    """Cria um usuario ativo com hash real para os cenarios de autenticacao.

    O helper evita repeticao e garante que o fluxo de login exercite a mesma
    verificacao de senha usada na implementacao do serviço.
    """

    # Monta o usuario base usado nos cenarios em que o login deve passar.
    return User(
        user_id="user-001",
        email="user@sura.com",
        # O hash e gerado pelo service real para que o teste use a mesma regra
        # aplicada pelo fluxo de autenticacao.
        password_hash=password_service.hash_password("Sura@123"),
        status=UserStatus.ACTIVE,
    )


def assert_standard_login_error(response: dict[str, object]) -> None:
    """Centraliza a validacao do contrato padronizado de erro."""

    # Garante que todas as falhas do RF-A01 retornem o mesmo envelope padrao.
    assert response == {
        "success": False,
        "error": {
            "code": AUTH_LOGIN_FAILED_CODE,
            "message": AUTH_LOGIN_FAILED_MESSAGE,
            "details": {},
        },
    }


class TestAuthServiceLoginSuccess:
    """Agrupa o cenario de autenticacao bem-sucedida.

    Esta classe protege o caso feliz do RF-A01: usuario ativo, senha correta,
    emissao de tokens e retorno padronizado de sucesso.
    """

    def test_login_returns_standard_success_response_for_a_valid_email_and_password(self) -> None:
        # Usa o service real de senha para validar o hash dentro do fluxo.
        password_service = PasswordService()
        # Repositorio e token service sao dependencias externas, entao ficam mockados.
        user_repository = Mock()
        token_service = Mock()

        # Prepara um usuario valido e ativo para o caso feliz.
        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        # Define os valores que o fluxo deve devolver quando emitir tokens.
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        # Instancia o caso de uso com as dependencias preparadas.
        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login usando email com espacos e caixa alta para tambem
        # exercitar a normalizacao do identificador.
        response = auth_service.login(email="  USER@SURA.COM  ", password="Sura@123")

        # Valida o contrato completo de sucesso devolvido pelo servico.
        assert response == {
            "success": True,
            "data": {
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "token_type": "Bearer",
                "expires_in": 900,
                "user": {
                    "id": "user-001",
                    "email": "user@sura.com",
                },
            },
        }
        # Confirma que o repositorio foi chamado com o email normalizado.
        user_repository.get_by_email.assert_called_once_with("user@sura.com")
        # Confirma que os tokens foram gerados para o usuario autenticado.
        token_service.generate_access_token.assert_called_once_with(active_user)
        token_service.generate_refresh_token.assert_called_once_with(active_user)


class TestAuthServiceLoginErrors:
    """Agrupa os cenarios de falha criticos previstos no RF-A01.

    Os testes desta classe garantem que o servico rejeita entradas invalidas sem
    emitir tokens e mantendo a mesma resposta neutra de erro.
    """

    def test_login_returns_standard_error_when_password_is_invalid(self) -> None:
        # Mesmo setup do caso feliz, mudando apenas a senha enviada no login.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # O usuario existe e esta ativo, entao a falha deve acontecer na senha.
        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user

        # Instancia o servico de autenticacao com dependencias controladas.
        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login com uma senha propositalmente incorreta.
        response = auth_service.login(email=active_user.email, password="SenhaErrada@123")

        # A resposta deve ser a falha padronizada do RF-A01.
        assert_standard_login_error(response)
        # O usuario foi encontrado, mas nenhum token pode ser emitido.
        user_repository.get_by_email.assert_called_once_with("user@sura.com")
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_login_returns_standard_error_when_user_is_inactive(self) -> None:
        # Prepara o service real de senha e mocks das dependencias externas.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # O usuario existe, mas seu status nao permite autenticacao.
        inactive_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash=password_service.hash_password("Sura@123"),
            status=UserStatus.INACTIVE,
        )
        user_repository.get_by_email.return_value = inactive_user

        # Instancia o caso de uso.
        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Mesmo com senha correta, o status inativo deve barrar o login.
        response = auth_service.login(email=inactive_user.email, password="Sura@123")

        # A resposta continua neutra e padronizada.
        assert_standard_login_error(response)
        # O repositorio participa do fluxo, mas token algum pode ser gerado.
        user_repository.get_by_email.assert_called_once_with("user@sura.com")
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_login_returns_standard_error_when_user_is_blocked(self) -> None:
        # Prepara a base do teste com service real de senha e mocks externos.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # O usuario existe, mas esta bloqueado para autenticacao.
        blocked_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash=password_service.hash_password("Sura@123"),
            status=UserStatus.BLOCKED,
        )
        user_repository.get_by_email.return_value = blocked_user

        # Instancia o servico de autenticacao.
        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Mesmo com senha valida, o status bloqueado deve interromper o login.
        response = auth_service.login(email=blocked_user.email, password="Sura@123")

        # O contrato de erro precisa continuar identico aos demais cenarios.
        assert_standard_login_error(response)
        # Nenhum token deve ser emitido quando o usuario nao pode autenticar.
        user_repository.get_by_email.assert_called_once_with("user@sura.com")
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()
    
    #desenvolva o teste para o retorno de erro padronizado quando o email não for encontrado
    def test_login_returns_standard_error_when_email_is_not_found(self) -> None:
        # Prepara o service real de senha e mocks das dependencias externas.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # O repositorio retorna None quando o email nao existe.
        user_repository.get_by_email.return_value = None

        # Instancia o caso de uso.
        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login com um email que nao esta cadastrado.
        response = auth_service.login(email="nonexistent@sura.com", password="Sura@123")

        # A resposta continua neutra e padronizada.
        assert_standard_login_error(response)
        # O repositorio participa do fluxo, mas token algum pode ser gerado.
        user_repository.get_by_email.assert_called_once_with("nonexistent@sura.com")
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

   
# Agrupa os testes relacionados a normalizacao do email, garantindo que o login seja consistente independentemente de espacos ou caixa alta no identificador.

class TestAuthServiceLoginInputNormalization:
    
    # testa se e-mail é normalizado antes da busca

    def test_login_normalizes_email_before_lookup(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Prepara um usuario valido e ativo para o caso feliz.
        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login usando email com espacos e caixa alta para exercitar a normalizacao.
        response = auth_service.login(email=" USER@SUR.COM ", password="Sura@123")

        # Verifica se o email foi normalizado antes da busca.
        user_repository.get_by_email.assert_called_once_with("user@sura.com")   
        
        
    # testa se e-mail vazio retorna erro padronizado
    
    def test_login_returns_standard_error_when_email_is_empty(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login com email vazio.
        response = auth_service.login(email="   ", password="Sura@123")

        # A resposta deve ser a falha padronizada do RF-A01.
        assert_standard_login_error(response)
        # O repositorio nao deve ser chamado quando o email e invalido.
        user_repository.get_by_email.assert_not_called()
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()
        
    #Testa se senha vazia retorna erro padronizado

    def test_login_returns_standard_error_when_password_is_empty(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login com senha vazia.
        response = auth_service.login(email="user@sura.com", password="")

        # A resposta deve ser a falha padronizada do RF-A01.
        assert_standard_login_error(response)
        # O repositorio nao deve ser chamado quando a senha e invalida.
        user_repository.get_by_email.assert_not_called()
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    #teste se e-mail com apenas espaços retorna erro padronizado

    def test_login_returns_standard_error_when_email_is_only_spaces(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login com email contendo apenas espaços.
        response = auth_service.login(email="     ", password="Sura@123")

        # A resposta deve ser a falha padronizada do RF-A01.
        assert_standard_login_error(response)
        # O repositorio nao deve ser chamado quando o email e invalido.
        user_repository.get_by_email.assert_not_called()
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()        
      
    #testa se senha com apenas espaços retorna erro padronizado

    def test_login_returns_standard_error_when_password_is_only_spaces(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login com senha contendo apenas espaços.
        response = auth_service.login(email="user@sura.com", password="     ")

        # A resposta deve ser a falha padronizada do RF-A01.
        assert_standard_login_error(response)
        # O repositorio nao deve ser chamado quando a senha e invalida.
        user_repository.get_by_email.assert_not_called()
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()        
        