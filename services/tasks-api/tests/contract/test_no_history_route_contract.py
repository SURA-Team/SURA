"""Nenhuma rota trata do historico (SPEC-035, T067; cenario 4.2).

Vale para as rotas do app (`app.openapi()`) e para o contrato oficial: o historico nao se
le, nao se altera e nao se apaga por HTTP. A SPEC-036 (T003) trouxe as operacoes que
alteram a tarefa; fora delas, nenhum `PUT`, `PATCH` ou `DELETE` existe. A operacao aprovada
que ainda nao tem rota entra na conferencia junto com o codigo.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from sura_common.contract_testing import implemented_paths

from tasks_api.main import API_PREFIX, create_app

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml"
)
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
CHANGING_METHODS = {"put", "patch", "delete"}
# `updateTask`, `deleteTask` e `changeTaskStatus`.
ALLOWED_CHANGES = {
    ("/tasks/{taskId}", "patch"),
    ("/tasks/{taskId}", "delete"),
    ("/tasks/{taskId}/status", "put"),
}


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
        "contrato": _operations(implemented_paths(contract)),
    }


def test_nenhuma_rota_trata_do_historico() -> None:
    for source, operations in _all_operations().items():
        for path, _ in operations:
            assert "history" not in path.lower(), (source, path)
            assert "historico" not in path.lower(), (source, path)


def test_so_as_operacoes_do_contrato_alteram_ou_apagam() -> None:
    for source, operations in _all_operations().items():
        changes = {
            (path.removeprefix(API_PREFIX), method)
            for path, method in operations
            if method in CHANGING_METHODS
        }
        assert changes <= ALLOWED_CHANGES, (source, changes - ALLOWED_CHANGES)
