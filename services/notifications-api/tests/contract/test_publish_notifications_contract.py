"""Contrato de `publishNotifications` (SPEC-040, T027; D3 e D6).

202 com `accepted` e `duplicate`; 400 `VALIDATION_ERROR` com `details.field` e nada
gravado (tudo ou nada); tipo de outro modulo; `pendingCount` so em tipo fora da central;
data no futuro; limites de 100 eventos e 500 destinatarios. Rodam com
`NOTIFICATIONS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import copy
from datetime import timedelta
from typing import Any

import pytest
from notifications_app import (
    NotificationsTestApp,
    build_notifications_app,
    service_headers,
)
from notifications_database import requires_postgres
from sqlalchemy import Engine, create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from stubs import TEST_CHAT_TYPE

from notifications_api.api.dependencies import get_session_factory
from notifications_api.infrastructure.database import NotificationEventModel
from notifications_api.settings import NotificationsSettings

pytestmark = requires_postgres

PATH = "/api/v1/notifications/events"
FILES = service_headers("arquivos")
USERS = service_headers("usuarios")


def _file_event(key: str = "file-123:released", **overrides: Any) -> dict[str, Any]:
    event: dict[str, Any] = {
        "eventKey": key,
        "type": "files.fileReleased",
        "occurredAt": "2026-12-14T11:50:00Z",
        "recipients": [{"userId": "user-3"}],
        "itemId": "file-123",
        "groupKey": "3f0d9c52-11f7-4a39-9a0e-6f6a5b1f2c77",
        "params": {"fileName": "Fachada Hotel Batel"},
    }
    event.update(overrides)
    return event


def _invitation_event(key: str) -> dict[str, Any]:
    return {
        "eventKey": key,
        "type": "users.invitationCancelled",
        "occurredAt": "2026-12-14T11:12:00Z",
        "actorId": "user-7",
        "recipients": [{"userId": "user-3"}],
        "itemId": "user-91",
        "groupKey": "6f1d2c3e-8a4b-4f0e-9d21-7c5b3a1e9f40",
        "params": {
            "invitedEmail": "marina.souza@exemplo.com",
            "propertyName": "Hotel Batel",
            "reason": "sector_inactivated",
            "resourceName": "Recepção",
        },
    }


def _events(app: NotificationsTestApp) -> list[NotificationEventModel]:
    with app.session_factory() as session:
        return list(session.scalars(select(NotificationEventModel)))


def _post(app: NotificationsTestApp, body: Any, headers: dict[str, str] = FILES) -> Any:
    return app.client.post(PATH, json=body, headers=headers)


def _assert_validation(response: Any, field: str, reason: str | None = None) -> None:
    assert response.status_code == 400, response.text
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]["field"] == field
    if reason is not None:
        assert error["details"]["reason"] == reason


# 202


def test_publicacao_aceita_grava_o_evento_e_responde_202(
    notifications_app: NotificationsTestApp,
) -> None:
    response = _post(notifications_app, {"events": [_file_event()]})

    assert response.status_code == 202
    assert response.json() == {
        "success": True,
        "data": {"results": [{"eventKey": "file-123:released", "outcome": "accepted"}]},
    }
    [event] = _events(notifications_app)
    assert (event.module, event.event_key, event.type) == (
        "files",
        "file-123:released",
        "files.fileReleased",
    )
    assert event.attempts == 0
    assert event.processed_at is None
    assert event.received_at == notifications_app.clock.now
    assert event.next_attempt_at == notifications_app.clock.now
    assert event.payload == {
        "recipients": [{"userId": "user-3"}],
        "itemId": "file-123",
        "groupKey": "3f0d9c52-11f7-4a39-9a0e-6f6a5b1f2c77",
        "params": {"fileName": "Fachada Hotel Batel"},
    }


def test_lote_do_contrato_com_dois_convites(notifications_app: NotificationsTestApp) -> None:
    body = {"events": [_invitation_event("b92-1"), _invitation_event("b92-2")]}

    response = _post(notifications_app, body, USERS)

    assert response.status_code == 202
    assert [r["outcome"] for r in response.json()["data"]["results"]] == ["accepted"] * 2
    assert len(_events(notifications_app)) == 2


def test_repetir_a_chave_devolve_duplicate_e_vale_a_primeira(
    notifications_app: NotificationsTestApp,
) -> None:
    _post(notifications_app, {"events": [_file_event()]})
    changed = _file_event(params={"fileName": "Outro nome"})

    response = _post(notifications_app, {"events": [changed, _file_event("file-124:released")]})

    assert response.status_code == 202
    assert response.json()["data"]["results"] == [
        {"eventKey": "file-123:released", "outcome": "duplicate"},
        {"eventKey": "file-124:released", "outcome": "accepted"},
    ]
    first = next(e for e in _events(notifications_app) if e.event_key == "file-123:released")
    assert first.payload is not None
    assert first.payload["params"] == {"fileName": "Fachada Hotel Batel"}


def test_mesma_chave_no_mesmo_pedido_grava_uma_vez(
    notifications_app: NotificationsTestApp,
) -> None:
    response = _post(notifications_app, {"events": [_file_event(), _file_event()]})

    assert [r["outcome"] for r in response.json()["data"]["results"]] == [
        "accepted",
        "duplicate",
    ]
    assert len(_events(notifications_app)) == 1


def test_mesma_chave_em_outro_modulo_e_outro_evento(
    notifications_app: NotificationsTestApp,
) -> None:
    _post(notifications_app, {"events": [_file_event("chave-1")]})
    event = {**_invitation_event("chave-1")}

    response = _post(notifications_app, {"events": [event]}, USERS)

    assert response.json()["data"]["results"][0]["outcome"] == "accepted"


def test_tipo_fora_da_central_aceita_pending_count(
    notifications_app: NotificationsTestApp,
) -> None:
    event = _file_event(
        "msg-1",
        type=TEST_CHAT_TYPE,
        recipients=[{"userId": "user-3", "pendingCount": 4}],
        params={},
    )

    response = _post(notifications_app, {"events": [event]}, service_headers("chat"))

    assert response.status_code == 202
    [stored] = _events(notifications_app)
    assert stored.payload is not None
    assert stored.payload["recipients"] == [{"userId": "user-3", "pendingCount": 4}]


def test_data_ate_5_minutos_no_futuro_e_aceita(notifications_app: NotificationsTestApp) -> None:
    future = notifications_app.clock.now + timedelta(minutes=5)
    event = _file_event(occurredAt=future.isoformat())

    assert _post(notifications_app, {"events": [event]}).status_code == 202


def test_sem_campos_opcionais(notifications_app: NotificationsTestApp) -> None:
    event = _file_event()
    del event["groupKey"]

    response = _post(notifications_app, {"events": [event]})

    assert response.status_code == 202
    [stored] = _events(notifications_app)
    assert stored.payload is not None
    assert "groupKey" not in stored.payload
    assert "actorId" not in stored.payload


def test_100_eventos_e_500_destinatarios_sao_aceitos(
    notifications_app: NotificationsTestApp,
) -> None:
    recipients = [{"userId": f"u-{n}"} for n in range(500)]
    events = [_file_event(f"k-{n}", recipients=recipients) for n in range(100)]

    response = _post(notifications_app, {"events": events})

    assert response.status_code == 202
    assert len(response.json()["data"]["results"]) == 100


# 400: tudo ou nada


# Marca o campo que sai do evento.
_REMOVE = object()

INVALID_CASES: list[tuple[str, Any, str, str | None]] = [
    ("tipo-desconhecido", {"type": "files.outro"}, "events[1].type", "invalid_format"),
    ("param-desconhecido", {"params": {"fileName": "a", "pasta": "b"}}, "events[1].params.pasta", None),
    ("param-obrigatorio-ausente", {"params": {}}, "events[1].params.fileName", "required"),
    ("sem-params", {"params": _REMOVE}, "events[1].params.fileName", "required"),
    ("params-nulo", {"params": None}, "events[1].params", "invalid_format"),
    ("actor-nulo", {"actorId": None}, "events[1].actorId", "invalid_format"),
    ("campo-desconhecido", {"title": "Texto pronto"}, "events[1].title", None),
    ("sem-destinatarios", {"recipients": []}, "events[1].recipients", "invalid_format"),
    ("destinatario-sem-id", {"recipients": [{}]}, "events[1].recipients[0].userId", "required"),
    (
        "pending-count-na-central",
        {"recipients": [{"userId": "u-1"}, {"userId": "u-2", "pendingCount": 2}]},
        "events[1].recipients[1].pendingCount",
        None,
    ),
    ("data-sem-fuso", {"occurredAt": "2026-12-14T11:50:00"}, "events[1].occurredAt", "invalid_format"),
    ("chave-longa", {"eventKey": "k" * 129}, "events[1].eventKey", "invalid_format"),
    ("item-ausente", {"itemId": _REMOVE}, "events[1].itemId", "required"),
    ("param-longo", {"params": {"fileName": "x" * 301}}, "events[1].params.fileName", "invalid_format"),
]


@pytest.mark.parametrize(
    ("changes", "field", "reason"),
    [case[1:] for case in INVALID_CASES],
    ids=[case[0] for case in INVALID_CASES],
)
def test_evento_invalido_recusa_o_lote_sem_gravar_nada(
    notifications_app: NotificationsTestApp,
    changes: dict[str, Any],
    field: str,
    reason: str | None,
) -> None:
    invalid = _file_event("file-2:released")
    for name, value in changes.items():
        if value is _REMOVE:
            invalid.pop(name)
        else:
            invalid[name] = value

    response = _post(notifications_app, {"events": [_file_event(), invalid]})

    _assert_validation(response, field, reason)
    assert "Fachada" not in response.text
    assert _events(notifications_app) == []


def test_tipo_de_outro_modulo_e_recusado(notifications_app: NotificationsTestApp) -> None:
    response = _post(notifications_app, {"events": [_invitation_event("k-1")]}, FILES)

    _assert_validation(response, "events[0].type", "invalid_format")
    assert _events(notifications_app) == []


@pytest.mark.parametrize(
    ("caller", "notification_type"),
    [
        ("usuarios", "files.fileReleased"),
        ("arquivos", "users.invitationCancelled"),
        ("chat", "tasks.testAssigned"),
        ("gerenciamento-de-tarefas", TEST_CHAT_TYPE),
    ],
)
def test_cada_consumidor_so_publica_o_proprio_modulo(
    notifications_app: NotificationsTestApp, caller: str, notification_type: str
) -> None:
    event = _file_event(type=notification_type)

    response = _post(notifications_app, {"events": [event]}, service_headers(caller))

    _assert_validation(response, "events[0].type", "invalid_format")


def test_arquivos_publica_foto_de_perfil(notifications_app: NotificationsTestApp) -> None:
    event = _file_event("photo-1", type="profile.photoRejected", params={})
    del event["groupKey"]

    assert _post(notifications_app, {"events": [event]}).status_code == 202


def test_motivo_fora_da_lista_e_recusado(notifications_app: NotificationsTestApp) -> None:
    event = _invitation_event("k-1")
    event["params"]["reason"] = "outro_motivo"

    response = _post(notifications_app, {"events": [event]}, USERS)

    _assert_validation(response, "events[0].params.reason", "invalid_format")


def test_data_mais_de_5_minutos_no_futuro_e_recusada(
    notifications_app: NotificationsTestApp,
) -> None:
    future = notifications_app.clock.now + timedelta(minutes=5, seconds=1)

    response = _post(notifications_app, {"events": [_file_event(occurredAt=future.isoformat())]})

    _assert_validation(response, "events[0].occurredAt", "invalid_format")
    assert _events(notifications_app) == []


def test_mais_de_100_eventos_e_recusado(notifications_app: NotificationsTestApp) -> None:
    events = [_file_event(f"k-{n}") for n in range(101)]

    _assert_validation(_post(notifications_app, {"events": events}), "events", "invalid_format")
    assert _events(notifications_app) == []


def test_mais_de_500_destinatarios_e_recusado(notifications_app: NotificationsTestApp) -> None:
    recipients = [{"userId": f"u-{n}"} for n in range(501)]

    response = _post(notifications_app, {"events": [_file_event(recipients=recipients)]})

    _assert_validation(response, "events[0].recipients", "invalid_format")


@pytest.mark.parametrize(
    ("body", "field"),
    [({}, "events"), ({"events": []}, "events"), ({"events": [], "extra": 1}, "events")],
)
def test_corpo_invalido(notifications_app: NotificationsTestApp, body: Any, field: str) -> None:
    response = _post(notifications_app, body)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_parametro_de_consulta_e_recusado(notifications_app: NotificationsTestApp) -> None:
    response = notifications_app.client.post(
        f"{PATH}?modo=teste", json={"events": [_file_event()]}, headers=FILES
    )

    _assert_validation(response, "modo")
    assert _events(notifications_app) == []


def test_erro_nao_ecoa_os_params(notifications_app: NotificationsTestApp) -> None:
    event = _invitation_event("k-1")
    event["params"]["segredo"] = "marina.souza@exemplo.com"

    response = _post(notifications_app, {"events": [event]}, USERS)

    assert response.status_code == 400
    assert "marina" not in response.text


# 401, 403 e 503


def test_sem_token_de_servico_e_401(notifications_app: NotificationsTestApp) -> None:
    response = notifications_app.client.post(PATH, json={"events": [_file_event()]})

    assert response.status_code == 401
    assert _events(notifications_app) == []


def test_consumidor_fora_da_lista_e_403(notifications_app: NotificationsTestApp) -> None:
    response = _post(
        notifications_app,
        {"events": [_file_event()]},
        service_headers("estrutura-organizacional"),
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_banco_fora_e_503() -> None:
    engine = create_engine(
        "postgresql+psycopg://ninguem:x@127.0.0.1:1/nada", connect_args={"connect_timeout": 1}
    )
    app = build_notifications_app(engine)
    app.client.app.dependency_overrides[get_session_factory] = lambda: sessionmaker(engine)

    response = _post(app, {"events": [_file_event()]})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_em_local_e_test_dispensa_o_token_e_aceita_qualquer_modulo(clean_engine: Engine) -> None:
    app = build_notifications_app(clean_engine, NotificationsSettings(sura_env="test"))
    events = [_file_event(), copy.deepcopy(_invitation_event("k-1"))]

    response = app.client.post(PATH, json={"events": events})

    assert response.status_code == 202
    with Session(clean_engine) as session:
        assert session.scalar(select(func.count()).select_from(NotificationEventModel)) == 2
