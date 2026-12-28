"""Apoio aos testes que comparam o codigo de um servico com um contrato OpenAPI.

O contrato entra na `dev` antes do codigo, e `x-sura-status` diz o que ainda falta (secao
"Contrato antes do codigo" do README de `docs/04-contratos/openapi/`). Este modulo so existe
para os testes e nao deve ser importado pelo codigo de producao.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

PLANNED = "APROVADO_NAO_IMPLEMENTADO"
ADJUSTING = "AJUSTE_APROVADO"


def _is_planned(value: Any) -> bool:
    return isinstance(value, dict) and value.get("x-sura-status") == PLANNED


def implemented_paths(contract: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Os caminhos do contrato sem as operacoes que ainda nao tem rota."""

    paths = {}
    for path, item in contract["paths"].items():
        kept = {key: value for key, value in item.items() if not _is_planned(value)}
        if kept.keys() - {"parameters"}:
            paths[path] = kept
    return paths


def planned_operations(contract: dict[str, Any]) -> set[str]:
    """O `operationId` das operacoes que ainda nao tem rota."""

    return {
        value["operationId"]
        for item in contract["paths"].values()
        for value in item.values()
        if _is_planned(value)
    }


def assert_matches_contract(
    code: Iterable[str], declared: Iterable[str], node: dict[str, Any], where: str = ""
) -> None:
    """Falha se o codigo nao tem exatamente o que o contrato declara. Com `AJUSTE_APROVADO` na
    operacao ou no esquema (`node`), o contrato ja pode ter mais do que o codigo."""

    code, declared = set(code), set(declared)
    missing = set() if node.get("x-sura-status") == ADJUSTING else declared - code
    if missing or code - declared:
        raise AssertionError(
            f"{where or 'codigo e contrato'}: so no contrato: {sorted(missing)}; so no codigo:"
            f" {sorted(code - declared)}. Se o contrato entrou antes do codigo, marque a operacao"
            f" ou o esquema com `x-sura-status: {ADJUSTING}`."
        )
