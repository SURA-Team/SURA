"""Nenhuma rota trata do historico nem altera ou apaga tarefas (T067; cenario 4.2).

Vale para as rotas do app (`app.openapi()`) e para o contrato oficial: o historico nao se
le, nao se altera e nao se apaga por HTTP nesta spec.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from tasks_api.main import create_app

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml"
)
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
FORBIDDEN_METHODS = {"put", "patch", "delete"}


def _operations(paths: dict) -> list[tuple[str, str]]:
    return [
        (path, method)
        for path, item in paths.items()
        for method in item
        if method in HTTP_METHODS
    ]


def _all_operations() -> dict[str, list[tuple[str, str]]]:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    return {
        "app": _operations(create_app().openapi()["paths"]),
        "contrato": _operations(contract["paths"]),
    }


def test_nenhuma_rota_trata_do_historico() -> None:
    for source, operations in _all_operations().items():
        for path, _ in operations:
            assert "history" not in path.lower(), (source, path)
            assert "historico" not in path.lower(), (source, path)


def test_nenhuma_rota_altera_ou_apaga() -> None:
    for source, operations in _all_operations().items():
        methods = {method for _, method in operations}
        assert methods.isdisjoint(FORBIDDEN_METHODS), (source, methods)
