"""Testes unitarios do fluxo de autenticacao do RF-A01.

Este arquivo cobre o caso feliz e os cenarios criticos de erro do login por
e-mail e senha. O foco permanece em regra de negocio: o repositório de usuario
e a emissao de tokens sao mockados, enquanto a verificacao de senha usa o
`PasswordService` real para exercitar o hash de ponta a ponta.
"""

from __future__ import annotations

from unittest.mock import Mock, call

from backend.auth.application.services import (
    AUTH_LOGIN_FAILED_CODE,
    AUTH_LOGIN_FAILED_MESSAGE,
    AUTH_REFRESH_FAILED_CODE,
    AUTH_REFRESH_FAILED_MESSAGE,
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


def assert_standard_refresh_error(response: dict[str, object]) -> None:
    """Centraliza a validacao do contrato padronizado de refresh falho."""

    # Garante que todas as falhas do refresh retornem o mesmo envelope padrao.
    assert response == {
        "success": False,
        "error": {
            "code": AUTH_REFRESH_FAILED_CODE,
            "message": AUTH_REFRESH_FAILED_MESSAGE,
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

    def test_login_returns_user_data_when_authentication_succeeds(self) -> None:
        # Este teste garante que o caso feliz devolve os dados minimos do
        # usuario autenticado, contrato esperado pelo cliente apos o login.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Prepara um usuario ativo e os tokens do retorno de sucesso.
        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para inspecionar apenas o bloco de dados do usuario.
        response = auth_service.login(email=active_user.email, password="Sura@123")

        # O payload deve expor somente os dados essenciais do usuario autenticado.
        assert response["data"]["user"] == {
            "id": "user-001",
            "email": "user@sura.com",
        }

    def test_login_returns_token_type_bearer_on_success(self) -> None:
        # Este teste protege o contrato do tipo de token devolvido no login,
        # necessario para o cliente montar o header Authorization corretamente.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o caso feliz e valida o tipo de token padronizado.
        response = auth_service.login(email=active_user.email, password="Sura@123")

        # O fluxo de autenticacao deve sinalizar Bearer como token_type.
        assert response["data"]["token_type"] == "Bearer"

    def test_login_returns_default_expiration_time_on_success(self) -> None:
        # Este teste garante que o tempo padrao de expiracao continue estavel
        # quando o caso de uso e instanciado sem configuracao customizada.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login usando a expiracao padrao definida pelo servico.
        response = auth_service.login(email=active_user.email, password="Sura@123")

        # O contrato atual do RF-A01 usa 900 segundos como valor padrao.
        assert response["data"]["expires_in"] == 900

    def test_login_emits_access_token_only_after_valid_credentials(self) -> None:
        # Este teste garante que o access token so e gerado depois que o fluxo
        # encontra o usuario e valida a senha com sucesso.
        user_repository = Mock()
        password_service = Mock()
        token_service = Mock()
        call_tracker = Mock()

        active_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash="stored-password-hash",
            status=UserStatus.ACTIVE,
        )
        user_repository.get_by_email.return_value = active_user
        password_service.verify_password.return_value = True
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        # O tracker permite afirmar a ordem das chamadas relevantes do caso feliz.
        call_tracker.attach_mock(user_repository, "user_repository")
        call_tracker.attach_mock(password_service, "password_service")
        call_tracker.attach_mock(token_service, "token_service")

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para observar a sequencia completa das dependencias.
        auth_service.login(email=active_user.email, password="Sura@123")

        # O token de acesso so pode ser emitido apos lookup e validacao da senha.
        assert call_tracker.mock_calls[:3] == [
            call.user_repository.get_by_email("user@sura.com"),
            call.password_service.verify_password("Sura@123", "stored-password-hash"),
            call.token_service.generate_access_token(active_user),
        ]

    def test_login_emits_refresh_token_only_after_valid_credentials(self) -> None:
        # Este teste garante que o refresh token tambem respeita a ordem do
        # fluxo e so e emitido apos as credenciais terem sido aprovadas.
        user_repository = Mock()
        password_service = Mock()
        token_service = Mock()
        call_tracker = Mock()

        active_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash="stored-password-hash",
            status=UserStatus.ACTIVE,
        )
        user_repository.get_by_email.return_value = active_user
        password_service.verify_password.return_value = True
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        # O tracker registra a ordem do fluxo ate a emissao do refresh token.
        call_tracker.attach_mock(user_repository, "user_repository")
        call_tracker.attach_mock(password_service, "password_service")
        call_tracker.attach_mock(token_service, "token_service")

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para garantir que o refresh nao seja emitido cedo demais.
        auth_service.login(email=active_user.email, password="Sura@123")

        # O refresh token deve ser gerado somente depois do access token no caso feliz.
        assert call_tracker.mock_calls == [
            call.user_repository.get_by_email("user@sura.com"),
            call.password_service.verify_password("Sura@123", "stored-password-hash"),
            call.token_service.generate_access_token(active_user),
            call.token_service.generate_refresh_token(active_user),
        ]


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
        response = auth_service.login(email=" USER@SURA.COM ", password="Sura@123")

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
        response = auth_service.login(email="", password="Sura@123")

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


class TestAuthServiceLoginResponseContract:
    """Agrupa os testes do contrato padronizado de resposta do login.

    Esta classe protege o envelope devolvido pelo RF-A01 para garantir
    consistencia entre o caso feliz e os cenarios de falha.
    """

    def test_login_success_returns_standard_success_envelope(self) -> None:
        # Este teste garante que o caso feliz continue usando o envelope
        # padronizado de sucesso esperado pelos consumidores do servico.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Prepara o usuario valido e os tokens do retorno de sucesso.
        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para validar o envelope externo da resposta.
        response = auth_service.login(email=active_user.email, password="Sura@123")

        # O contrato de sucesso deve expor success=True e o bloco data.
        assert set(response.keys()) == {"success", "data"}
        assert response["success"] is True

    def test_login_error_returns_standard_error_envelope(self) -> None:
        # Este teste garante que as falhas do login devolvam o envelope
        # padronizado de erro, sem variar a estrutura externa da resposta.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Forca uma falha neutra usando um email inexistente.
        user_repository.get_by_email.return_value = None

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login em um cenario que deve resultar em erro padronizado.
        response = auth_service.login(email="naoexiste@sura.com", password="Sura@123")

        # O contrato de erro deve expor success=False e o bloco error.
        assert set(response.keys()) == {"success", "error"}
        assert response["success"] is False

    def test_login_error_returns_expected_error_code(self) -> None:
        # Este teste protege o codigo de erro funcional usado pelo RF-A01,
        # evitando quebra de contrato para quem consome a resposta de falha.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Um usuario inexistente ja e suficiente para produzir a falha neutra.
        user_repository.get_by_email.return_value = None

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para validar apenas o codigo de erro devolvido.
        response = auth_service.login(email="naoexiste@sura.com", password="Sura@123")

        # O codigo deve permanecer estavel para o contrato atual.
        assert response["error"]["code"] == AUTH_LOGIN_FAILED_CODE

    def test_login_error_returns_expected_error_message(self) -> None:
        # Este teste garante que a mensagem neutra de autenticacao falha
        # permaneça padronizada e sem expor detalhes internos do motivo.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Forca o fluxo de erro usando um identificador inexistente.
        user_repository.get_by_email.return_value = None

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para validar a mensagem funcional da falha.
        response = auth_service.login(email="naoexiste@sura.com", password="Sura@123")

        # A mensagem deve continuar neutra e aderente ao contrato atual.
        assert response["error"]["message"] == AUTH_LOGIN_FAILED_MESSAGE

    def test_login_success_returns_expected_payload_structure(self) -> None:
        # Este teste garante que o payload interno do sucesso mantenha a
        # estrutura esperada pelo frontend e por outros consumidores do login.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Prepara o caso feliz para inspecionar apenas a forma do payload.
        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para validar a estrutura do bloco data.
        response = auth_service.login(email=active_user.email, password="Sura@123")

        # O payload deve preservar as chaves publicas do contrato de sucesso.
        assert set(response["data"].keys()) == {
            "access_token",
            "refresh_token",
            "token_type",
            "expires_in",
            "user",
        }
        assert set(response["data"]["user"].keys()) == {"id", "email"}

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
      
    # testa se senha com apenas espacos retorna erro padronizado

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


class TestAuthServiceLoginDependencies:
    """Agrupa os testes de interacao do login com dependencias externas.

    Esta classe protege as chamadas esperadas entre o caso de uso de login
    e os servicos externos de repositorio, senha e emissao de tokens.
    """

    def test_login_calls_user_repository_only_once(self) -> None:
        # Este teste garante que o caso de uso consulte o repositorio apenas
        # uma vez por tentativa valida de login, evitando acessos redundantes.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Prepara o caso feliz para observar somente a quantidade de consultas.
        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para validar a interacao com o repositorio.
        auth_service.login(email=" USER@SURA.COM ", password="Sura@123")

        # O repositorio deve ser acionado somente uma vez com o e-mail normalizado.
        user_repository.get_by_email.assert_called_once_with("user@sura.com")

    def test_login_calls_password_service_with_plain_password_and_stored_hash(self) -> None:
        # Este teste garante que a verificacao de senha receba exatamente a
        # senha informada pelo usuario e o hash persistido do repositorio.
        user_repository = Mock()
        password_service = Mock()
        token_service = Mock()

        # Monta um usuario ativo com hash conhecido para validar os argumentos.
        active_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash="stored-password-hash",
            status=UserStatus.ACTIVE,
        )
        user_repository.get_by_email.return_value = active_user
        password_service.verify_password.return_value = True
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para inspecionar a chamada ao servico de senha.
        auth_service.login(email=active_user.email, password="Sura@123")

        # A comparacao deve usar a senha em texto puro e o hash salvo do usuario.
        password_service.verify_password.assert_called_once_with(
            "Sura@123",
            "stored-password-hash",
        )

    def test_login_calls_access_token_generation_once_on_success(self) -> None:
        # Este teste garante que o access token seja emitido uma unica vez
        # quando o fluxo de login e concluido com sucesso.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Prepara um usuario valido para o caso feliz.
        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para validar a emissao do token de acesso.
        auth_service.login(email=active_user.email, password="Sura@123")

        # O access token deve ser gerado exatamente uma vez no caso feliz.
        token_service.generate_access_token.assert_called_once_with(active_user)

    def test_login_calls_refresh_token_generation_once_on_success(self) -> None:
        # Este teste garante que o refresh token tambem seja emitido uma unica vez
        # quando o login termina com autenticacao valida.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        # Prepara um usuario valido e os retornos esperados do servico de token.
        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login para validar a emissao do refresh token.
        auth_service.login(email=active_user.email, password="Sura@123")

        # O refresh token deve ser gerado exatamente uma vez no caso feliz.
        token_service.generate_refresh_token.assert_called_once_with(active_user)

    def test_login_does_not_call_repository_when_email_is_blank(self) -> None:
        # Este teste garante que entradas em branco sejam barradas antes de
        # consultar o repositorio, preservando recursos e o contrato neutro.
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa o login com um e-mail em branco para validar o short-circuit.
        response = auth_service.login(email="     ", password="Sura@123")

        # O repositorio nao deve ser consultado em payload invalido.
        assert_standard_login_error(response)
        user_repository.get_by_email.assert_not_called()


class TestAuthServiceRefreshTokenSuccess:
    """Agrupa o caso feliz do fluxo de renovacao por refresh token.

    Esta classe protege o comportamento esperado quando o refresh token e
    valido e o usuario vinculado ainda pode renovar a sessao.
    """

    def test_refresh_returns_new_tokens_for_a_valid_refresh_token(self) -> None:
        # Este teste garante que um refresh token valido produza um novo par
        # de tokens e mantenha o contrato padronizado de sucesso do servico.
        user_repository = Mock()
        password_service = Mock()
        token_service = Mock()

        # Prepara um usuario ativo devolvido pela validacao do refresh token.
        active_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash="stored-password-hash",
            status=UserStatus.ACTIVE,
        )
        token_service.validate_refresh_token.return_value = active_user
        token_service.generate_access_token.return_value = "new-access-token"
        token_service.generate_refresh_token.return_value = "new-refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa a renovacao usando um refresh token valido.
        response = auth_service.refresh(refresh_token="valid-refresh-token")

        # O retorno deve seguir o mesmo envelope padronizado usado na emissao.
        assert response == {
            "success": True,
            "data": {
                "access_token": "new-access-token",
                "refresh_token": "new-refresh-token",
                "token_type": "Bearer",
                "expires_in": 900,
                "user": {
                    "id": "user-001",
                    "email": "user@sura.com",
                },
            },
        }
        token_service.validate_refresh_token.assert_called_once_with("valid-refresh-token")
        token_service.generate_access_token.assert_called_once_with(active_user)
        token_service.generate_refresh_token.assert_called_once_with(active_user)


class TestAuthServiceRefreshTokenErrors:
    """Agrupa os cenarios de falha do fluxo de renovacao por refresh token.

    Esta classe garante que a renovacao responda com erro neutro e sem emitir
    novos tokens quando o refresh token ou o usuario nao forem elegiveis.
    """

    def test_refresh_returns_standard_error_when_refresh_token_is_invalid(self) -> None:
        # Este teste garante que um refresh token invalido seja rejeitado com
        # erro padronizado, sem renovacao de sessao.
        user_repository = Mock()
        password_service = Mock()
        token_service = Mock()

        # A porta de token retorna None quando o token nao pode ser validado.
        token_service.validate_refresh_token.return_value = None

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa a renovacao com um token invalido.
        response = auth_service.refresh(refresh_token="invalid-refresh-token")

        # O fluxo deve manter a resposta neutra e nao emitir novos tokens.
        assert_standard_refresh_error(response)
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_refresh_returns_standard_error_when_refresh_token_is_expired(self) -> None:
        # Este teste garante que expiracao do refresh token seja tratada como
        # falha neutra, sem diferenciar detalhes para o consumidor externo.
        user_repository = Mock()
        password_service = Mock()
        token_service = Mock()

        # A validacao do token falha explicitamente quando o token esta expirado.
        token_service.validate_refresh_token.side_effect = ValueError("refresh token expired")

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa a renovacao com um token expirado.
        response = auth_service.refresh(refresh_token="expired-refresh-token")

        # O contrato de erro deve permanecer padronizado e neutro.
        assert_standard_refresh_error(response)
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_refresh_returns_standard_error_when_user_is_inactive(self) -> None:
        # Este teste garante que um usuario inativo nao possa renovar tokens,
        # mesmo quando o refresh token ja tenha sido validado com sucesso.
        user_repository = Mock()
        password_service = Mock()
        token_service = Mock()

        # O token e valido, mas o status do usuario impede a renovacao.
        inactive_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash="stored-password-hash",
            status=UserStatus.INACTIVE,
        )
        token_service.validate_refresh_token.return_value = inactive_user

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa a renovacao para validar o bloqueio por status inativo.
        response = auth_service.refresh(refresh_token="valid-refresh-token")

        # A resposta continua neutra e nenhum novo token deve ser emitido.
        assert_standard_refresh_error(response)
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_refresh_returns_standard_error_when_user_is_blocked(self) -> None:
        # Este teste garante que um usuario bloqueado tambem nao possa renovar
        # tokens, ainda que o refresh token informado seja valido.
        user_repository = Mock()
        password_service = Mock()
        token_service = Mock()

        # O token e valido, mas o status bloqueado interrompe o fluxo.
        blocked_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash="stored-password-hash",
            status=UserStatus.BLOCKED,
        )
        token_service.validate_refresh_token.return_value = blocked_user

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa a renovacao para validar o bloqueio por status do usuario.
        response = auth_service.refresh(refresh_token="valid-refresh-token")

        # O contrato de erro deve ser preservado e nenhum token emitido.
        assert_standard_refresh_error(response)
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_refresh_does_not_emit_tokens_when_refresh_token_is_invalid(self) -> None:
        # Este teste garante que um refresh token invalido pare o fluxo antes
        # de qualquer emissao de novo access token ou refresh token.
        user_repository = Mock()
        password_service = Mock()
        token_service = Mock()

        # A validacao falha e impede o restante do processo de renovacao.
        token_service.validate_refresh_token.return_value = None

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        # Executa a renovacao com token invalido para validar o short-circuit.
        response = auth_service.refresh(refresh_token="invalid-refresh-token")

        # O fluxo deve falhar cedo e nao emitir token algum.
        assert_standard_refresh_error(response)
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()
