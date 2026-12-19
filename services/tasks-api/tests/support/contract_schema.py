"""Confere uma resposta com o esquema do contrato oficial de Gerenciamento de Tarefas.

`assert_matches_notifications` confere, do mesmo jeito, o evento que o tasks-api publica
no contrato de Notificacoes (SPEC-037).

Cobre so o que o contrato usa: `$ref`, `type`, `required`, `additionalProperties: false`,
`nullable`, `enum`, `minLength`, `maxLength`, `pattern`, `maxItems` e os formatos `date`,
`date-time` e `uri`. O esquema e lido do YAML do contrato, sem copia nos testes: uma
mudanca no contrato que o servico nao acompanhe quebra o teste.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from httpx import Response

CONTRACTS_DIR = Path(__file__).resolve().parents[4] / "docs/04-contratos/openapi"
CONTRACT = CONTRACTS_DIR / "gerenciamento-de-tarefas.openapi.yaml"
NOTIFICATIONS_CONTRACT = CONTRACTS_DIR / "notificacoes.openapi.yaml"


@lru_cache
def _load(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _contract() -> dict[str, Any]:
    return _load(CONTRACT)


def notifications_contract() -> dict[str, Any]:
    return _load(NOTIFICATIONS_CONTRACT)


def assert_matches(value: Any, schema_name: str) -> None:
    """Falha com a lista de diferencas se `value` nao segue `components.schemas.<nome>`."""

    errors = list(_check(value, {"$ref": f"#/components/schemas/{schema_name}"}, "$"))
    assert not errors, errors


def assert_matches_notifications(value: Any, schema_name: str) -> None:
    """Como `assert_matches`, no contrato de Notificacoes."""

    schema = {"$ref": f"#/components/schemas/{schema_name}"}
    errors = list(_check(value, schema, "$", notifications_contract()))
    assert not errors, errors


def contract_example(response_name: str) -> Any:
    """O `example` de `components.responses.<nome>`, para conferir codigo e mensagem."""

    response = _contract()["components"]["responses"][response_name]
    return response["content"]["application/json"]["example"]


def assert_error_example(response: Response, status_code: int, response_name: str) -> None:
    """A recusa com o codigo HTTP, o codigo de erro e a mensagem do exemplo do contrato."""

    assert response.status_code == status_code, response.text
    assert_matches(response.json(), "Error")
    error, example = response.json()["error"], contract_example(response_name)["error"]
    assert (error["code"], error["message"]) == (example["code"], example["message"])


def _resolve(schema: dict[str, Any], root: dict[str, Any] | None = None) -> dict[str, Any]:
    while "$ref" in schema:
        node: Any = root if root is not None else _contract()
        for part in schema["$ref"].removeprefix("#/").split("/"):
            node = node[part]
        schema = node
    return schema


def _check(
    value: Any, schema: dict[str, Any], path: str, root: dict[str, Any] | None = None
) -> Iterator[str]:
    schema = _resolve(schema, root)
    # `nullable: true` do OpenAPI 3.0, como `onTimePercent` (SPEC-038).
    if value is None and schema.get("nullable"):
        return
    if "enum" in schema and value not in schema["enum"]:
        yield f"{path}: fora do enum"
    kind = schema.get("type")
    if kind == "object":
        yield from _check_object(value, schema, path, root)
    elif kind == "array":
        if not isinstance(value, list):
            yield f"{path}: nao e lista"
            return
        if len(value) > schema.get("maxItems", len(value)):
            yield f"{path}: itens demais"
        for index, item in enumerate(value):
            yield from _check(item, schema["items"], f"{path}[{index}]", root)
    elif kind == "string":
        yield from _check_string(value, schema, path)
    elif kind == "boolean" and not isinstance(value, bool):
        yield f"{path}: nao e booleano"
    elif kind == "integer" and (isinstance(value, bool) or not isinstance(value, int)):
        yield f"{path}: nao e inteiro"


def _check_object(
    value: Any, schema: dict[str, Any], path: str, root: dict[str, Any] | None = None
) -> Iterator[str]:
    if not isinstance(value, dict):
        yield f"{path}: nao e objeto"
        return
    properties = schema.get("properties", {})
    for name in schema.get("required", []):
        if name not in value:
            yield f"{path}.{name}: obrigatorio ausente"
    for name, item in value.items():
        if name in properties:
            yield from _check(item, properties[name], f"{path}.{name}", root)
        elif schema.get("additionalProperties") is False:
            yield f"{path}.{name}: campo fora do contrato"


def _check_string(value: Any, schema: dict[str, Any], path: str) -> Iterator[str]:
    if not isinstance(value, str):
        yield f"{path}: nao e texto"
        return
    if len(value) < schema.get("minLength", 0):
        yield f"{path}: curto demais"
    if len(value) > schema.get("maxLength", len(value)):
        yield f"{path}: longo demais"
    if "pattern" in schema and not re.search(schema["pattern"], value):
        yield f"{path}: fora do padrao"
    fmt = schema.get("format")
    try:
        if fmt == "date":
            date.fromisoformat(value)
            if len(value) != 10:
                yield f"{path}: data fora do formato"
        elif fmt == "date-time":
            if datetime.fromisoformat(value).tzinfo is None:
                yield f"{path}: data e hora sem fuso"
        elif fmt == "uri" and not re.match(r"^[a-z][a-z0-9+.-]*://", value):
            yield f"{path}: nao e URI"
    except ValueError:
        yield f"{path}: formato {fmt} invalido"


def assert_validation_error(response: Response) -> dict[str, Any]:
    """HTTP 400 `VALIDATION_ERROR`, com a mensagem dos exemplos do contrato; devolve o
    `details` (SPEC-039)."""

    assert response.status_code == 400, response.text
    assert_matches(response.json(), "Error")
    examples = _contract()["components"]["responses"]["ValidationError"]["content"][
        "application/json"
    ]["examples"]
    expected = next(iter(examples.values()))["value"]["error"]
    error = response.json()["error"]
    assert (error["code"], error["message"]) == (expected["code"], expected["message"])
    return error["details"]
