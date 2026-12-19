"""Confere uma resposta com o contrato oficial de Estrutura Organizacional (DEC-016, q7).

Cobre so o que o historico usa: `$ref`, `type`, `nullable`, `required`,
`additionalProperties: false`, `enum`, `maxItems` e o formato `date-time`. O esquema e lido
do YAML do contrato, sem copia nos testes: uma mudanca no contrato que o servico nao
acompanhe quebra o teste.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml"
)
_TYPES = {"string": str, "boolean": bool, "integer": int, "array": list, "object": dict}


@lru_cache
def contract() -> dict[str, Any]:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


def operation(operation_id: str) -> dict[str, Any]:
    """A operacao do contrato, com o caminho em `path`."""

    for path, item in contract()["paths"].items():
        for value in item.values():
            if isinstance(value, dict) and value.get("operationId") == operation_id:
                return {**value, "path": path}

    raise AssertionError(f"{operation_id} nao esta no contrato")


def resolve(node: dict[str, Any]) -> dict[str, Any]:
    while "$ref" in node:
        target: Any = contract()
        for part in node["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        node = target

    return node


def assert_matches_schema(value: Any, schema_name: str) -> None:
    """Falha com a lista de diferencas se `value` nao segue `components.schemas.<nome>`."""

    _assert(value, {"$ref": f"#/components/schemas/{schema_name}"})


def assert_matches_response(body: Any, operation_id: str, status_code: int) -> None:
    """Falha se o corpo nao segue a resposta JSON da operacao para aquele status."""

    response = resolve(operation(operation_id)["responses"][str(status_code)])
    _assert(body, response["content"]["application/json"]["schema"])


def _assert(value: Any, schema: dict[str, Any]) -> None:
    errors = list(_check(value, schema, "$"))
    assert not errors, errors


def _check(value: Any, schema: dict[str, Any], path: str) -> Iterator[str]:
    schema = resolve(schema)
    if value is None and schema.get("nullable"):
        return
    if "enum" in schema and value not in schema["enum"]:
        yield f"{path}: fora do enum"

    kind = schema.get("type")
    # Sem `type`, qualquer valor serve: `previousValue` e `newValue`.
    if kind is None:
        return
    if not isinstance(value, _TYPES[kind]) or (kind == "integer" and isinstance(value, bool)):
        yield f"{path}: nao e {kind}"
        return

    if kind == "object":
        yield from _check_object(value, schema, path)
    elif kind == "array":
        if len(value) > schema.get("maxItems", len(value)):
            yield f"{path}: itens demais"
        for index, item in enumerate(value):
            yield from _check(item, schema["items"], f"{path}[{index}]")
    elif schema.get("format") == "date-time" and not _is_utc(value):
        yield f"{path}: nao e data e hora em UTC"


def _check_object(value: dict[str, Any], schema: dict[str, Any], path: str) -> Iterator[str]:
    properties = schema.get("properties", {})
    for name in schema.get("required", []):
        if name not in value:
            yield f"{path}.{name}: obrigatorio ausente"
    for name, item in value.items():
        if name in properties:
            yield from _check(item, properties[name], f"{path}.{name}")
        elif schema.get("additionalProperties") is False:
            yield f"{path}.{name}: campo fora do contrato"


def _is_utc(value: str) -> bool:
    offset = datetime.fromisoformat(value).utcoffset()

    return offset is not None and not offset
