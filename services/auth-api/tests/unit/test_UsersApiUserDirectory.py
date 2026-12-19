"""Cliente das consultas ao Servico de Usuarios (TASK-AUTH-029, ADR-025, HLD 5.4).

O Servico de Usuarios e simulado por httpx.MockTransport; a verificacao contra o mock
do Prism pelo Toxiproxy fica registrada no pull request.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import httpx
import pytest

from auth_api.application.ports.user_directory import (
    UserDirectoryUnavailableError,
    UserIdentity,
)
from auth_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiUserDirectory,
    build_users_api_user_directory,
)
from auth_api.settings import AuthSettings

BASE_URL = "http://usuarios.local/api/v1"
EMAIL = "adriana.almeida@exemplo.com"
IDENTITY_BODY = {
    "success": True,
    "data": {"id": "user-1", "email": EMAIL, "status": "active"},
}
NOT_FOUND_BODY = {
    "success": False,
    "error": {"code": "USER_NOT_FOUND", "message": "Usuário não encontrado."},
}

Handler = Callable[[httpx.Request], httpx.Response]


class Recorder:
    """Responde em sequencia e guarda cada requisicao recebida."""

    def __init__(self, *steps: httpx.Response | Exception) -> None:
        self.steps = list(steps)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        step = self.steps.pop(0) if len(self.steps) > 1 else self.steps[0]

        if isinstance(step, Exception):
            raise step

        return step


def _directory(
    handler: Handler,
    *,
    max_retries: int = 1,
    failure_threshold: int = 5,
) -> UsersApiUserDirectory:
    return UsersApiUserDirectory(
        client=httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler)),
        circuit_breaker=CircuitBreaker(failure_threshold=failure_threshold, reset_timeout_seconds=30),
        max_retries=max_retries,
    )


def _ok() -> httpx.Response:
    return httpx.Response(200, json=IDENTITY_BODY)


def test_ConsultaPorEmailDevolveIdentificadorEmailESituacao() -> None:
    recorder = Recorder(_ok())

    identity = _directory(recorder).find_by_email(EMAIL, correlation_id="corr-1")

    assert identity == UserIdentity(user_id="user-1", email=EMAIL, status="active")
    request = recorder.requests[0]
    assert request.method == "GET"
    assert request.url.path == "/api/v1/users/identity"
    assert request.url.params["email"] == EMAIL
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_ConsultaPorIdentificadorUsaOCaminhoDoContrato() -> None:
    recorder = Recorder(_ok())

    _directory(recorder).get_by_id("user/1")

    # O identificador e codificado: nao escapa do segmento do caminho.
    assert recorder.requests[0].url.raw_path == b"/api/v1/users/user%2F1/identity"


def test_UsuarioNaoEncontradoDevolveNoneSemContarFalha() -> None:
    recorder = Recorder(httpx.Response(404, json=NOT_FOUND_BODY))
    directory = _directory(recorder, failure_threshold=1)

    assert directory.find_by_email(EMAIL) is None
    assert directory.find_by_email(EMAIL) is None
    assert len(recorder.requests) == 2


def test_404SemUserNotFoundEIndisponibilidade() -> None:
    # Um endereco mal configurado nao pode virar "usuario inexistente" em silencio.
    recorder = Recorder(httpx.Response(404, json={"detail": "Not Found"}))

    with pytest.raises(UserDirectoryUnavailableError):
        _directory(recorder).find_by_email(EMAIL)


def test_TimeoutNaoERepetidoETerminaNaPrimeiraTentativa() -> None:
    recorder = Recorder(httpx.ReadTimeout("lento"))

    with pytest.raises(UserDirectoryUnavailableError):
        _directory(recorder, max_retries=3).find_by_email(EMAIL)

    assert len(recorder.requests) == 1


def test_QuedaDeConexaoERepetidaEAConsultaSeRecupera() -> None:
    recorder = Recorder(httpx.ConnectError("caiu"), _ok())

    identity = _directory(recorder).get_by_id("user-1")

    assert identity is not None
    assert len(recorder.requests) == 2


def test_QuedaDeConexaoPersistenteEsgotaAsTentativas() -> None:
    recorder = Recorder(httpx.ConnectError("caiu"))

    with pytest.raises(UserDirectoryUnavailableError):
        _directory(recorder, max_retries=2).get_by_id("user-1")

    assert len(recorder.requests) == 3


def test_Erro5xxERepetidoUmaVez() -> None:
    recorder = Recorder(httpx.Response(503), _ok())

    assert _directory(recorder).find_by_email(EMAIL) is not None
    assert len(recorder.requests) == 2


def test_TodasAsConsultasSaoLeiturasGet() -> None:
    recorder = Recorder(httpx.RemoteProtocolError("reset"), httpx.Response(503), _ok())
    directory = _directory(recorder, max_retries=2)

    directory.find_by_email(EMAIL)

    assert {request.method for request in recorder.requests} == {"GET"}


def test_CircuitoAbreDepoisDeFalhasSeguidasESemAlcancarOServico() -> None:
    recorder = Recorder(httpx.Response(500))
    directory = _directory(recorder, max_retries=0, failure_threshold=3)

    for _ in range(3):
        with pytest.raises(UserDirectoryUnavailableError):
            directory.find_by_email(EMAIL)

    chamadas_antes = len(recorder.requests)

    with pytest.raises(UserDirectoryUnavailableError):
        directory.get_by_id("user-1")

    assert chamadas_antes == 3
    assert len(recorder.requests) == chamadas_antes


def test_OutroErroDoHttpxNaChamadaDeTesteNaoTravaOCircuito() -> None:
    # Um DecodingError na chamada de teste do meio aberto precisa reabrir o circuito,
    # e nao deixar a chamada de teste presa para sempre.
    agora = [0.0]
    recorder = Recorder(httpx.Response(500), httpx.DecodingError("compressao invalida"), _ok())
    directory = UsersApiUserDirectory(
        client=httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(recorder)),
        circuit_breaker=CircuitBreaker(
            failure_threshold=1,
            reset_timeout_seconds=30,
            clock=lambda: agora[0],
        ),
        max_retries=0,
    )

    with pytest.raises(UserDirectoryUnavailableError):
        directory.find_by_email(EMAIL)

    agora[0] = 31.0
    with pytest.raises(UserDirectoryUnavailableError):
        directory.find_by_email(EMAIL)

    agora[0] = 62.0
    assert directory.find_by_email(EMAIL) is not None
    assert len(recorder.requests) == 3


@pytest.mark.parametrize(
    "body",
    [
        {"success": True},
        {"success": True, "data": {"id": "user-1", "email": EMAIL}},
        {"success": True, "data": {"id": "", "email": EMAIL, "status": "active"}},
    ],
)
def test_RespostaForaDoContratoEIndisponibilidade(body: dict) -> None:
    with pytest.raises(UserDirectoryUnavailableError):
        _directory(Recorder(httpx.Response(200, json=body))).find_by_email(EMAIL)


def test_LogDeFalhaNaoContemEmailNemIdentificador(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING)
    recorder = Recorder(httpx.ConnectError(f"caiu ao consultar {EMAIL}"))

    with pytest.raises(UserDirectoryUnavailableError):
        _directory(recorder, max_retries=0).find_by_email(EMAIL)

    with pytest.raises(UserDirectoryUnavailableError):
        _directory(recorder, max_retries=0).get_by_id("user-secreto")

    registros = caplog.text + repr([record.__dict__ for record in caplog.records])
    assert EMAIL not in registros
    assert "user-secreto" not in registros
    assert caplog.records


def test_LogDeFalhaTrazMotivoECorrelacaoNaMensagem(caplog: pytest.LogCaptureFixture) -> None:
    # Sem formatter, os campos de extra= somem; o motivo precisa estar na mensagem.
    caplog.set_level(logging.WARNING)
    recorder = Recorder(httpx.ConnectError("caiu"))

    with pytest.raises(UserDirectoryUnavailableError):
        _directory(recorder, max_retries=0).find_by_email(EMAIL, correlation_id="corr-9")

    mensagem = caplog.messages[0]
    assert "event=network_error" in mensagem
    assert "correlation_id=corr-9" in mensagem
    assert "ConnectError" in mensagem


def test_ClienteUsaEnderecoETimeoutDaConfiguracao() -> None:
    settings = AuthSettings(users_api_base_url="http://toxiproxy:8667", users_api_timeout_seconds=0.75)

    directory = build_users_api_user_directory(settings)

    request = directory._client.build_request("GET", "users/identity")
    assert str(request.url) == "http://toxiproxy:8667/users/identity"
    assert directory._client.timeout.read == 0.75


# --- Token de servico da propria Auth API (ADR-031; DEC-118 q1; TASK-USER-034) ----------


class Tokens:
    """Token de servico assinado pela propria Auth API (DEC-118 q1), simulado."""

    def __init__(self, falha: Exception | None = None) -> None:
        self.versao = 1
        self.invalidados: list[str] = []
        self.pedidos: list[tuple[str, str | None]] = []
        self.falha = falha

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        if self.falha is not None:
            raise self.falha
        self.pedidos.append((audience, correlation_id))
        return f"servico-{audience}-{self.versao}"

    def invalidate(self, audience: str) -> None:
        self.invalidados.append(audience)
        self.versao += 1


def _directory_com_token(handler: Handler, tokens: Tokens) -> UsersApiUserDirectory:
    return UsersApiUserDirectory(
        client=httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler)),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=1,
        service_tokens=tokens,
    )


def _recusa_do_token() -> httpx.Response:
    return httpx.Response(
        401, json={"success": False, "error": {"code": "AUTH_ACCESS_TOKEN_FAILED", "message": "x"}}
    )


def test_AsConsultasDeIdentidadeLevamOTokenDeServicoParaUsuarios() -> None:
    recorder = Recorder(_ok())
    tokens = Tokens()
    directory = _directory_com_token(recorder, tokens)

    directory.find_by_email(EMAIL, correlation_id="corr-1")
    directory.get_by_id("user-1")

    assert [request.headers["Authorization"] for request in recorder.requests] == [
        "Bearer servico-usuarios-1",
        "Bearer servico-usuarios-1",
    ]
    assert tokens.pedidos == [("usuarios", "corr-1"), ("usuarios", None)]


def test_401RenovaOTokenERepeteAConsultaUmaVez() -> None:
    recorder = Recorder(_recusa_do_token(), _ok())
    tokens = Tokens()

    identity = _directory_com_token(recorder, tokens).find_by_email(EMAIL)

    assert identity == UserIdentity(user_id="user-1", email=EMAIL, status="active")
    assert tokens.invalidados == ["usuarios"]
    assert [request.headers["Authorization"] for request in recorder.requests] == [
        "Bearer servico-usuarios-1",
        "Bearer servico-usuarios-2",
    ]


def test_401DepoisDaRenovacaoEIndisponibilidadeSemContarFalha() -> None:
    recorder = Recorder(_recusa_do_token())
    directory = _directory_com_token(recorder, Tokens())

    with pytest.raises(UserDirectoryUnavailableError):
        directory.find_by_email(EMAIL)

    assert len(recorder.requests) == 2
    # O Servico de Usuarios respondeu: a recusa nao abre o circuito.
    assert directory._circuit_breaker._consecutive_failures == 0


def test_SemOTokenDeServicoAConsultaNaoSai(caplog: pytest.LogCaptureFixture) -> None:
    from sura_common.service_auth import ServiceTokenUnavailableError

    recorder = Recorder(_ok())
    directory = _directory_com_token(
        recorder, Tokens(falha=ServiceTokenUnavailableError(error_type="RuntimeError"))
    )

    with caplog.at_level(logging.WARNING), pytest.raises(UserDirectoryUnavailableError):
        directory.find_by_email(EMAIL, correlation_id="corr-9")

    assert recorder.requests == []
    assert "service_token_unavailable" in caplog.text


def test_ClienteMontadoComOTokenDeServico() -> None:
    tokens = Tokens()

    directory = build_users_api_user_directory(AuthSettings(), service_tokens=tokens)

    assert directory._service_tokens is tokens
