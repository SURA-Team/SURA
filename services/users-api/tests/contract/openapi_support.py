"""Confere uma resposta com o esquema do contrato oficial de Usuarios (SPEC-015).

O esquema e lido do YAML do contrato, sem copia nos testes: uma mudanca no contrato que o
servico nao acompanhe quebra o teste. Cobre so o que os esquemas de usuario usam: `$ref`,
`allOf`, `type`, `required`, `additionalProperties: false`, `enum` e os formatos `date` e
`date-time`.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

CONTRACT = (
    Path(__file__).resolve().parents[4] / "docs/04-contratos/openapi/usuarios.openapi.yaml"
)
_TYPES: dict[str, type] = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "integer": int,
}


@lru_cache
def _contract() -> dict[str, Any]:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


def assert_matches(value: Any, schema_name: str) -> None:
    """Falha com a lista de diferencas se `value` nao segue `components.schemas.<nome>`."""

    errors = list(_check(value, {"$ref": f"#/components/schemas/{schema_name}"}, "$"))
    assert not errors, errors


def schema_enum(schema_name: str) -> list[str]:
    """Valores do `enum` de `components.schemas.<nome>`."""

    return _contract()["components"]["schemas"][schema_name]["enum"]


def _resolve(schema: dict[str, Any]) -> dict[str, Any]:
    while "$ref" in schema:
        node: Any = _contract()
        for part in schema["$ref"].removeprefix("#/").split("/"):
            node = node[part]
        schema = node
    return schema


def _check(value: Any, schema: dict[str, Any], path: str) -> Iterator[str]:
    schema = _resolve(schema)
    for part in schema.get("allOf", []):
        yield from _check(value, part, path)
    if "enum" in schema and value not in schema["enum"]:
        yield f"{path}: fora do enum"

    kind = schema.get("type")
    if kind is None:
        return
    if not isinstance(value, _TYPES[kind]) or (kind == "integer" and isinstance(value, bool)):
        yield f"{path}: nao e {kind}"
    elif kind == "object":
        yield from _check_object(value, schema, path)
    elif kind == "array":
        for index, item in enumerate(value):
            yield from _check(item, schema["items"], f"{path}[{index}]")
    elif kind == "string":
        yield from _check_format(value, schema.get("format"), path)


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


def _check_format(value: str, fmt: str | None, path: str) -> Iterator[str]:
    try:
        if fmt == "date":
            date.fromisoformat(value)
        elif fmt == "date-time" and datetime.fromisoformat(value).tzinfo is None:
            yield f"{path}: data e hora sem fuso"
    except ValueError:
        yield f"{path}: formato {fmt} invalido"
