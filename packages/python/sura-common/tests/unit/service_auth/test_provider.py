"""Pedido, cache e renovacao do token de servico pelo chamador (ADR-031, SPEC-022 T086)."""

from __future__ import annotations

import threading
from collections.abc import Mapping
from typing import Any

import pytest

from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError

SERVICE_ID = "chat"
SECRET = "segredo-de-teste-com-mais-de-32-caracteres"


class FakeAuthApi:
    """Emite tokens numerados e guarda os pedidos recebidos."""

    def __init__(self, expires_in: Any = 900) -> None:
        self.requests: list[tuple[dict[str, str], str | None]] = []
        self.expires_in = expires_in
        self.response: Any = None
        self.error: ServiceTokenUnavailableError | None = None

    def __call__(self, body: Mapping[str, str], correlation_id: str | None) -> Any:
        self.requests.append((dict(body), correlation_id))
        if self.error is not None:
            raise self.error
        if self.response is not None:
            return self.response
        return {
            "success": True,
            "data": {
                "serviceToken": f"token-{len(self.requests)}-{body['audience']}",
                "tokenType": "Bearer",
                "expiresIn": self.expires_in,
            },
        }


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _provider(
    auth: FakeAuthApi, clock: FakeClock, failure_backoff_seconds: float = 5
) -> ServiceTokenProvider:
    return ServiceTokenProvider(
        service_id=SERVICE_ID,
        service_secret=SECRET,
        request_token=auth,
        clock=clock,
        refresh_margin_seconds=60,
        failure_backoff_seconds=failure_backoff_seconds,
    )


class GatedAuthApi(FakeAuthApi):
    """Segura o pedido de `gated_audience` ate `release` ser liberado."""

    def __init__(self, gated_audience: str) -> None:
        super().__init__()
        self.gated_audience = gated_audience
        self.entered = threading.Event()
        self.release = threading.Event()

    def __call__(self, body: Mapping[str, str], correlation_id: str | None) -> Any:
        if body["audience"] == self.gated_audience:
            self.entered.set()
            assert self.release.wait(timeout=5), "o teste nao liberou o pedido"
        return super().__call__(body, correlation_id)


def _run(target: Any, *args: Any) -> tuple[threading.Thread, list[Any]]:
    result: list[Any] = []
    thread = threading.Thread(target=lambda: result.append(target(*args)), daemon=True)
    thread.start()
    return thread, result


def test_PedidoLevaIdentificadorSegredoDestinoECorrelacao() -> None:
    auth = FakeAuthApi()

    token = _provider(auth, FakeClock()).token_for("usuarios", "corr-1")

    assert token == "token-1-usuarios"
    assert auth.requests == [
        ({"serviceId": SERVICE_ID, "serviceSecret": SECRET, "audience": "usuarios"}, "corr-1")
    ]


def test_TokenFicaEmCacheAtePoucoAntesDeVencer() -> None:
    auth, clock = FakeAuthApi(expires_in=900), FakeClock()
    provider = _provider(auth, clock)

    first = provider.token_for("usuarios")
    clock.now += 900 - 60 - 1
    assert provider.token_for("usuarios") == first
    assert len(auth.requests) == 1

    clock.now += 1
    assert provider.token_for("usuarios") == "token-2-usuarios"
    assert len(auth.requests) == 2


def test_ValidadeCurtaRenovaNaMetadeDoTempo() -> None:
    auth, clock = FakeAuthApi(expires_in=60), FakeClock()
    provider = _provider(auth, clock)

    provider.token_for("usuarios")
    clock.now += 29
    provider.token_for("usuarios")
    assert len(auth.requests) == 1

    clock.now += 1
    provider.token_for("usuarios")
    assert len(auth.requests) == 2


def test_CadaDestinoTemOProprioToken() -> None:
    auth = FakeAuthApi()
    provider = _provider(auth, FakeClock())

    assert provider.token_for("usuarios") == "token-1-usuarios"
    assert provider.token_for("arquivos") == "token-2-arquivos"
    assert provider.token_for("usuarios") == "token-1-usuarios"
    assert [body["audience"] for body, _ in auth.requests] == ["usuarios", "arquivos"]


def test_InvalidarForcaNovoPedidoSoDaqueleDestino() -> None:
    auth = FakeAuthApi()
    provider = _provider(auth, FakeClock())
    provider.token_for("usuarios")
    provider.token_for("arquivos")

    provider.invalidate("usuarios")

    assert provider.token_for("usuarios") == "token-3-usuarios"
    assert provider.token_for("arquivos") == "token-2-arquivos"


def test_FalhaDaAuthApiSobeENaoFicaEmCache() -> None:
    auth, clock = FakeAuthApi(), FakeClock()
    auth.error = ServiceTokenUnavailableError(status_code=401)
    provider = _provider(auth, clock)

    with pytest.raises(ServiceTokenUnavailableError) as raised:
        provider.token_for("usuarios")
    assert raised.value.status_code == 401

    auth.error = None
    clock.now += 5
    assert provider.token_for("usuarios") == "token-2-usuarios"


def test_DepoisDaFalhaODestinoEsperaAntesDePedirDeNovo() -> None:
    auth, clock = FakeAuthApi(), FakeClock()
    auth.error = ServiceTokenUnavailableError(error_type="ConnectTimeout")
    provider = _provider(auth, clock)

    with pytest.raises(ServiceTokenUnavailableError):
        provider.token_for("usuarios")

    # Durante a espera, a falha volta na hora, com o mesmo motivo, sem chamar a Auth API.
    auth.error = None
    clock.now += 4.9
    with pytest.raises(ServiceTokenUnavailableError) as raised:
        provider.token_for("usuarios")
    assert raised.value.error_type == "ConnectTimeout"
    assert len(auth.requests) == 1
    # A espera e so daquele destino.
    assert provider.token_for("estrutura-organizacional") == "token-2-estrutura-organizacional"

    clock.now += 0.1
    assert provider.token_for("usuarios") == "token-3-usuarios"


def test_EsperaDepoisDaFalhaNaoPodeSerNegativa() -> None:
    with pytest.raises(ValueError, match="espera"):
        _provider(FakeAuthApi(), FakeClock(), failure_backoff_seconds=-1)


def test_PedidoLentoDeUmDestinoNaoSeguraOCacheNemOutroDestino() -> None:
    auth = GatedAuthApi(gated_audience="arquivos")
    provider = _provider(auth, FakeClock())
    assert provider.token_for("usuarios") == "token-1-usuarios"

    slow, _ = _run(provider.token_for, "arquivos")
    assert auth.entered.wait(timeout=5)

    # Com o pedido de `arquivos` parado na Auth API, o cache e outro destino respondem.
    cached, cached_result = _run(provider.token_for, "usuarios")
    other, other_result = _run(provider.token_for, "estrutura-organizacional")
    cached.join(timeout=2)
    other.join(timeout=2)
    assert cached_result == ["token-1-usuarios"]
    assert other_result == ["token-2-estrutura-organizacional"]

    auth.release.set()
    slow.join(timeout=5)
    assert not slow.is_alive()


def test_ChamadasSimultaneasDoMesmoDestinoFazemUmPedidoSo() -> None:
    auth = GatedAuthApi(gated_audience="usuarios")
    provider = _provider(auth, FakeClock())

    first, first_result = _run(provider.token_for, "usuarios")
    assert auth.entered.wait(timeout=5)
    second, second_result = _run(provider.token_for, "usuarios")

    auth.release.set()
    first.join(timeout=5)
    second.join(timeout=5)
    assert first_result == second_result == ["token-1-usuarios"]
    assert len(auth.requests) == 1


@pytest.mark.parametrize(
    "response",
    [
        {},
        {"data": None},
        {"data": {"serviceToken": "", "expiresIn": 900}},
        {"data": {"serviceToken": 123, "expiresIn": 900}},
        {"data": {"serviceToken": "token", "expiresIn": 0}},
        {"data": {"serviceToken": "token", "expiresIn": True}},
        {"data": {"serviceToken": "token", "expiresIn": "900"}},
        [],
    ],
)
def test_RespostaForaDoContratoViraTokenIndisponivel(response: Any) -> None:
    auth = FakeAuthApi()
    auth.response = response

    with pytest.raises(ServiceTokenUnavailableError) as raised:
        _provider(auth, FakeClock()).token_for("usuarios")
    assert raised.value.error_type == "InvalidResponse"


def test_SegredoNaoApareceNoReprNemNoErro() -> None:
    auth = FakeAuthApi()
    auth.response = {}
    provider = _provider(auth, FakeClock())

    with pytest.raises(ServiceTokenUnavailableError) as raised:
        provider.token_for("usuarios")

    assert SECRET not in repr(provider)
    assert SECRET not in str(raised.value)
    assert SECRET not in repr(raised.value)


@pytest.mark.parametrize(("service_id", "secret"), [("", SECRET), (SERVICE_ID, "")])
def test_IdentificadorESegredoSaoObrigatorios(service_id: str, secret: str) -> None:
    with pytest.raises(ValueError):
        ServiceTokenProvider(
            service_id=service_id, service_secret=secret, request_token=FakeAuthApi()
        )
