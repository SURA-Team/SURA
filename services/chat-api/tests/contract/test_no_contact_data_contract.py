"""Nenhuma resposta de sucesso do Chat traz dado de contato (T075; FR-003, SC-003).

Percorre todas as operacoes publicas com respostas de sucesso, com colegas que tem foto,
cargo e propriedade, e falha se aparecer `email`, `phone`, `cpf`, `address` ou
`birthDate` em qualquer nivel.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres

pytestmark = requires_postgres

FORBIDDEN = {"email", "phone", "cpf", "address", "birthDate"}
BASE = "/api/v1/chat"


def _keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in _keys(v)}
    if isinstance(value, list):
        return {k for v in value for k in _keys(v)}
    return set()


def test_nenhuma_resposta_de_sucesso_traz_contato(chat_app: ChatTestApp) -> None:
    chat_app.structure.put_property("p-1")
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id, "active", "p-1", photo_file_id=f"foto-{user_id}")
    headers = token("u-1", "chat.channels.create")
    client = chat_app.client

    responses = []
    responses.append(client.get(f"{BASE}/directory", headers=headers))
    direct = client.post(f"{BASE}/direct-conversations", json={"userId": "u-2"}, headers=headers)
    group = client.post(
        f"{BASE}/groups", json={"name": "G", "participantIds": ["u-2"]}, headers=headers
    )
    channel = client.post(
        f"{BASE}/channels", json={"name": "C", "participantIds": ["u-2"]}, headers=headers
    )
    responses += [direct, group, channel]
    responses.append(client.get(f"{BASE}/conversations", headers=headers))
    for created in (direct, group, channel):
        conversation_id = created.json()["data"]["id"]
        responses.append(client.get(f"{BASE}/conversations/{conversation_id}", headers=headers))
        responses.append(
            client.get(f"{BASE}/conversations/{conversation_id}/participants", headers=headers)
        )
        responses.append(
            client.get(f"{BASE}/conversations/{conversation_id}/history", headers=headers)
        )

    assert len(responses) == 14
    for response in responses:
        assert response.status_code in (200, 201), response.text
        assert not (_keys(response.json()) & FORBIDDEN), response.request.url
