"""Emissores do FCM e do APNs com `httpx.MockTransport` (SPEC-040, T039; D7 e D8).

Pedidos ao FCM e ao APNs, JWT assinado com chave de teste (RS256 e ES256), canal, `tag`,
`apns-collapse-id`, `thread-id`, expiracao de 24 horas, ate 2 repeticoes em 429 e 5xx,
token recusado e plataforma sem credencial. Nenhum pedido sai da maquina.
"""

from __future__ import annotations

import base64
import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from notifications_api.domain.push import PushDevice, PushMessage, PushOutcome
from notifications_api.infrastructure.push.apns_sender import (
    PRODUCTION_HOST,
    SANDBOX_HOST,
    ApnsPushSender,
)
from notifications_api.infrastructure.push.fake_sender import (
    LOGGER_NAME as FAKE_LOGGER_NAME,
)
from notifications_api.infrastructure.push.fake_sender import FakePushSender
from notifications_api.infrastructure.push.fcm_sender import (
    CHANNEL_SILENT,
    CHANNEL_WITH_SOUND,
    SEND_URL,
    TOKEN_URL,
    FcmPushSender,
)
from notifications_api.infrastructure.push.routing_sender import (
    RoutingPushSender,
    build_push_sender,
)
from notifications_api.settings import ApnsSettings, FcmSettings, NotificationsSettings

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
CARD = "c" * 64
MESSAGE = PushMessage(
    title="Arquivo liberado",
    body="Um arquivo que você enviou foi liberado.",
    card_key=CARD,
    with_sound=True,
    data={"type": "files.fileReleased", "module": "files", "itemId": "file-1", "screen": "file"},
)
ANDROID = PushDevice(id="d-1", platform="android", push_token="token-android")
IPHONE = PushDevice(id="d-2", platform="ios", push_token="token-iphone")

RSA_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
EC_KEY = ec.generate_private_key(ec.SECP256R1())


def _pem(key: Any) -> str:
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


FCM = FcmSettings(project_id="sura-teste", client_email="push@sura.iam", private_key=_pem(RSA_KEY))
APNS = ApnsSettings(
    team_id="TEAM123", key_id="KEY456", private_key=_pem(EC_KEY), bundle_id="br.sura.app"
)


def _b64decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def _jwt_parts(token: str) -> tuple[dict[str, Any], dict[str, Any], bytes, bytes]:
    header, claims, signature = token.split(".")
    return (
        json.loads(_b64decode(header)),
        json.loads(_b64decode(claims)),
        f"{header}.{claims}".encode(),
        _b64decode(signature),
    )


Handler = Callable[[httpx.Request], httpx.Response]


def _client(handler: Handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


# FCM


class FcmServer:
    """FCM de mentira: emite o token OAuth e responde ao envio com a lista de status."""

    def __init__(self, *responses: httpx.Response) -> None:
        self.responses = list(responses)
        self.token_requests: list[httpx.Request] = []
        self.sends: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if str(request.url) == TOKEN_URL:
            self.token_requests.append(request)
            return httpx.Response(200, json={"access_token": "oauth-1", "expires_in": 3600})
        self.sends.append(request)
        return self.responses.pop(0) if self.responses else httpx.Response(200, json={})


def _fcm(server: FcmServer) -> FcmPushSender:
    return FcmPushSender(FCM, _client(server), clock=lambda: NOW)


def test_fcm_pede_o_token_oauth_com_jwt_rs256_e_envia_a_mensagem() -> None:
    server = FcmServer()

    assert _fcm(server).send(ANDROID, MESSAGE) is PushOutcome.SENT

    [token_request] = server.token_requests
    form = dict(item.split("=", 1) for item in token_request.content.decode().split("&"))
    assert form["grant_type"] == "urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Ajwt-bearer"
    header, claims, signing_input, signature = _jwt_parts(
        httpx.QueryParams(token_request.content.decode())["assertion"]
    )
    assert header == {"alg": "RS256", "typ": "JWT"}
    assert claims["iss"] == "push@sura.iam"
    assert claims["aud"] == TOKEN_URL
    assert claims["scope"] == "https://www.googleapis.com/auth/firebase.messaging"
    assert claims["exp"] - claims["iat"] == 3600
    RSA_KEY.public_key().verify(signature, signing_input, padding.PKCS1v15(), hashes.SHA256())

    [send] = server.sends
    assert str(send.url) == SEND_URL.format(project_id="sura-teste")
    assert send.headers["Authorization"] == "Bearer oauth-1"
    message = json.loads(send.content)["message"]
    assert message["token"] == "token-android"
    assert message["notification"] == {"title": MESSAGE.title, "body": MESSAGE.body}
    assert message["data"] == dict(MESSAGE.data)
    assert message["android"]["ttl"] == "86400s"
    assert message["android"]["notification"] == {"tag": CARD, "channel_id": CHANNEL_WITH_SOUND}


def test_fcm_usa_o_canal_sem_som_nos_seguintes_e_reaproveita_o_token() -> None:
    server = FcmServer()
    sender = _fcm(server)
    silent = PushMessage("t", "b", CARD, with_sound=False, data={})

    sender.send(ANDROID, MESSAGE)
    sender.send(ANDROID, silent)

    assert len(server.token_requests) == 1
    channel = json.loads(server.sends[1].content)["message"]["android"]["notification"]
    assert channel["channel_id"] == CHANNEL_SILENT


@pytest.mark.parametrize("status", [429, 500, 503])
def test_fcm_repete_ate_duas_vezes_em_429_e_5xx(status: int) -> None:
    server = FcmServer(*(httpx.Response(status, json={}) for _ in range(3)))

    assert _fcm(server).send(ANDROID, MESSAGE) is PushOutcome.FAILED
    assert len(server.sends) == 3


def test_fcm_entrega_na_repeticao() -> None:
    server = FcmServer(httpx.Response(503, json={}), httpx.Response(200, json={}))

    assert _fcm(server).send(ANDROID, MESSAGE) is PushOutcome.SENT
    assert len(server.sends) == 2


def test_fcm_repete_no_tempo_esgotado() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == TOKEN_URL:
            return httpx.Response(200, json={"access_token": "oauth-1", "expires_in": 3600})
        calls.append(1)
        raise httpx.ReadTimeout("tempo esgotado", request=request)

    assert FcmPushSender(FCM, _client(handler)).send(ANDROID, MESSAGE) is PushOutcome.FAILED
    assert len(calls) == 3


def test_fcm_unregistered_e_token_recusado() -> None:
    body = {
        "error": {
            "code": 404,
            "status": "NOT_FOUND",
            "details": [{"errorCode": "UNREGISTERED"}],
        }
    }
    server = FcmServer(httpx.Response(404, json=body))

    assert _fcm(server).send(ANDROID, MESSAGE) is PushOutcome.TOKEN_REJECTED
    assert len(server.sends) == 1


def test_fcm_400_comum_nao_repete_nem_apaga() -> None:
    server = FcmServer(httpx.Response(400, json={"error": {"status": "INVALID_ARGUMENT"}}))

    assert _fcm(server).send(ANDROID, MESSAGE) is PushOutcome.FAILED
    assert len(server.sends) == 1


# APNs


class ApnsServer:
    def __init__(self, *responses: httpx.Response) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.responses.pop(0) if self.responses else httpx.Response(200)


def _apns(server: ApnsServer, settings: ApnsSettings = APNS) -> ApnsPushSender:
    return ApnsPushSender(settings, _client(server), clock=lambda: NOW)


def test_apns_envia_com_jwt_es256_e_o_cartao_do_grupo() -> None:
    server = ApnsServer()

    assert _apns(server).send(IPHONE, MESSAGE) is PushOutcome.SENT

    [request] = server.requests
    assert str(request.url) == f"{PRODUCTION_HOST}/3/device/token-iphone"
    headers = request.headers
    assert headers["apns-topic"] == "br.sura.app"
    assert headers["apns-push-type"] == "alert"
    assert headers["apns-collapse-id"] == CARD
    assert int(headers["apns-expiration"]) == int(NOW.timestamp()) + 24 * 60 * 60

    scheme, token = headers["authorization"].split(" ")
    assert scheme == "bearer"
    header, claims, signing_input, signature = _jwt_parts(token)
    assert header == {"alg": "ES256", "kid": "KEY456"}
    assert claims == {"iss": "TEAM123", "iat": int(NOW.timestamp())}
    r, s = int.from_bytes(signature[:32], "big"), int.from_bytes(signature[32:], "big")
    EC_KEY.public_key().verify(
        encode_dss_signature(r, s), signing_input, ec.ECDSA(hashes.SHA256())
    )

    body = json.loads(request.content)
    assert body["aps"] == {
        "alert": {"title": MESSAGE.title, "body": MESSAGE.body},
        "thread-id": CARD,
        "sound": "default",
    }
    assert body["itemId"] == "file-1"


def test_apns_sem_som_nos_seguintes_e_sandbox() -> None:
    server = ApnsServer()
    settings = ApnsSettings(**{**APNS.__dict__, "use_sandbox": True})
    silent = PushMessage("t", "b", CARD, with_sound=False, data={})

    _apns(server, settings).send(IPHONE, silent)

    [request] = server.requests
    assert str(request.url).startswith(SANDBOX_HOST)
    assert "sound" not in json.loads(request.content)["aps"]


@pytest.mark.parametrize("status", [429, 500])
def test_apns_repete_ate_duas_vezes(status: int) -> None:
    server = ApnsServer(*(httpx.Response(status, json={}) for _ in range(3)))

    assert _apns(server).send(IPHONE, MESSAGE) is PushOutcome.FAILED
    assert len(server.requests) == 3


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(410, json={"reason": "Unregistered"}),
        httpx.Response(400, json={"reason": "BadDeviceToken"}),
    ],
    ids=["410", "bad-device-token"],
)
def test_apns_token_recusado(response: httpx.Response) -> None:
    server = ApnsServer(response)

    assert _apns(server).send(IPHONE, MESSAGE) is PushOutcome.TOKEN_REJECTED
    assert len(server.requests) == 1


def test_apns_renova_o_token_do_provedor_vencido() -> None:
    server = ApnsServer(httpx.Response(403, json={"reason": "ExpiredProviderToken"}))

    assert _apns(server).send(IPHONE, MESSAGE) is PushOutcome.SENT
    assert len(server.requests) == 2


# Escolha do emissor


def test_local_e_test_usam_o_emissor_simulado() -> None:
    sender = build_push_sender(NotificationsSettings(sura_env="test"))

    assert isinstance(sender.sender_for("android"), FakePushSender)
    assert sender.sender_for("android") is sender.sender_for("ios")


def test_push_simulado_aparece_na_saida_padrao_sem_os_textos(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # O handler guarda a saida de quando foi criado: comeca sem ele, na saida deste teste.
    monkeypatch.setattr(logging.getLogger(FAKE_LOGGER_NAME), "handlers", [])
    sender = build_push_sender(NotificationsSettings(sura_env="test"))

    sender.send(ANDROID, MESSAGE)

    linhas = [json.loads(linha) for linha in capsys.readouterr().out.splitlines()]
    registro = next(item for item in linhas if item.get("eventType") == "push_simulated")
    assert registro["cardKey"] == MESSAGE.card_key
    assert registro["withSound"] is MESSAGE.with_sound
    assert MESSAGE.title not in json.dumps(registro, ensure_ascii=False)
    assert MESSAGE.body not in json.dumps(registro, ensure_ascii=False)
    assert "token-android" not in json.dumps(registro)


def test_plataforma_sem_credencial_fica_desligada() -> None:
    settings = NotificationsSettings(
        sura_env="homologacao", service_client_secret="segredo", fcm=FCM
    )

    sender = build_push_sender(settings, fcm_client=_client(FcmServer()))

    assert sender.platforms == frozenset({"android"})
    assert sender.send(IPHONE, MESSAGE) is PushOutcome.DISABLED
    assert sender.send(ANDROID, MESSAGE) is PushOutcome.SENT


def test_sem_nenhuma_credencial_nada_e_enviado() -> None:
    settings = NotificationsSettings(sura_env="producao", service_client_secret="segredo")

    sender = build_push_sender(settings)

    assert isinstance(sender, RoutingPushSender)
    assert sender.platforms == frozenset()
    assert sender.send(ANDROID, MESSAGE) is PushOutcome.DISABLED
