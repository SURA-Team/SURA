"""Conferencia de respostas e eventos contra os esquemas dos contratos de Chat (SPEC-024).

Le o Contrato OpenAPI de Chat e o Contrato WebSocket do Chat de `docs/04-contratos/` e
valida com o `jsonschema`, resolvendo as referencias entre os dois arquivos, como a de
`message.created` ao esquema `Message` do OpenAPI.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

REPO_ROOT = Path(__file__).resolve().parents[4]
OPENAPI_PATH = REPO_ROOT / "docs/04-contratos/openapi/chat.openapi.yaml"
ASYNCAPI_PATH = REPO_ROOT / "docs/04-contratos/websocket/chat.asyncapi.yaml"
# Enderecos ficticios com a mesma relacao de pastas dos arquivos, para o `$ref` relativo
# `../openapi/chat.openapi.yaml#...` do contrato WebSocket resolver.
OPENAPI_URI = "https://sura.local/contratos/openapi/chat.openapi.yaml"
ASYNCAPI_URI = "https://sura.local/contratos/websocket/chat.asyncapi.yaml"


@lru_cache
def _registry() -> Registry:
    resources = [
        (OPENAPI_URI, yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))),
        (ASYNCAPI_URI, yaml.safe_load(ASYNCAPI_PATH.read_text(encoding="utf-8"))),
    ]
    return Registry().with_resources(
        (uri, Resource(contents=contents, specification=DRAFT202012))
        for uri, contents in resources
    )


def _validate(instance: Any, ref: str) -> None:
    validator = Draft202012Validator(
        {"$ref": ref},
        registry=_registry(),
        format_checker=Draft202012Validator.FORMAT_CHECKER,
    )
    errors = sorted(validator.iter_errors(instance), key=lambda error: list(error.path))
    assert not errors, [f"{list(e.path)}: {e.message}" for e in errors]


def assert_openapi_schema(instance: Any, schema_name: str) -> None:
    _validate(instance, f"{OPENAPI_URI}#/components/schemas/{schema_name}")


def assert_asyncapi_schema(instance: Any, schema_name: str) -> None:
    _validate(instance, f"{ASYNCAPI_URI}#/components/schemas/{schema_name}")


def assert_asyncapi_payload(instance: Any, message_name: str) -> None:
    """Confere o `payload` de uma mensagem do contrato WebSocket, como `ping` e `pong`."""

    _validate(instance, f"{ASYNCAPI_URI}#/components/messages/{message_name}/payload")
