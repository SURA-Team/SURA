"""As versoes anteriores so sao gravadas, nunca lidas pela aplicacao (SPEC-031, T026;
cenario 1.2; ADR-059, item 6; pesquisa R5).

- A porta `MessageVersionRepository` tem um so metodo, o de inclusao.
- O adaptador PostgreSQL nao tem metodo publico alem dele.
- Nenhum caso de uso, rota ou montagem chama outro metodo no repositorio de versoes, nem
  consulta a tabela `message_versions` diretamente.

A porta e o adaptador entram pela T034, que espera o merge do #206 (ADR-059): ate la, os
testes que dependem deles sao pulados. A busca no codigo ja vale hoje.
"""

from __future__ import annotations

import ast
import inspect
import re
from dataclasses import fields
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path

import pytest

from chat_api.application.ports import repositories

SRC = Path(repositories.__file__).resolve().parents[3]
VERSIONS_TABLE = "message_versions"
# Nome do modelo SQLAlchemy da tabela (plano, `MessageVersion`; T033).
VERSIONS_MODEL = "MessageVersionModel"
ADAPTER_MODULE = "chat_api.infrastructure.postgres_message_version_repository"
# Pastas que atendem as rotas publicas: nenhuma le versoes.
PUBLIC_LAYERS = ("application", "api", "domain")

requires_port = pytest.mark.skipif(
    not hasattr(repositories, "MessageVersionRepository"),
    reason="A porta MessageVersionRepository entra pela T034, que espera o merge do #206.",
)


def _public_methods(cls: type) -> list[str]:
    return sorted(
        name
        for name, value in vars(cls).items()
        if not name.startswith("_") and inspect.isfunction(value)
    )


def _port_method() -> str:
    methods = _public_methods(repositories.MessageVersionRepository)
    assert len(methods) == 1, methods
    return methods[0]


def _versions_field() -> str:
    names = [
        field.name
        for field in fields(repositories.Repositories)
        if "MessageVersionRepository" in str(field.type)
    ]
    assert len(names) == 1, names
    return names[0]


@requires_port
def test_a_porta_so_tem_o_metodo_de_inclusao() -> None:
    method = _port_method()

    assert method.startswith(("add", "append", "insert", "record", "save")), method


@requires_port
def test_o_adaptador_nao_tem_leitura_publica() -> None:
    if find_spec(ADAPTER_MODULE) is None:
        pytest.skip("O adaptador PostgreSQL entra pela T034, que espera o merge do #206.")
    module = import_module(ADAPTER_MODULE)
    adapters = [
        value
        for value in vars(module).values()
        if inspect.isclass(value) and value.__module__ == module.__name__
        and value.__name__.endswith("Repository")
    ]

    assert adapters
    for adapter in adapters:
        assert _public_methods(adapter) == [_port_method()], adapter.__name__


@requires_port
def test_nenhum_caso_de_uso_chama_outro_metodo_do_repositorio_de_versoes() -> None:
    attribute = _versions_field()
    allowed = _port_method()
    calls: list[str] = []
    for path in _python_files(PUBLIC_LAYERS):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            # `<algo>.<repositorio de versoes>.<metodo>`
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Attribute)
                and node.value.attr == attribute
                and node.attr != allowed
            ):
                calls.append(f"{path.relative_to(SRC)}:{node.lineno} {node.attr}")

    assert calls == []


def test_nenhuma_camada_publica_consulta_a_tabela_de_versoes() -> None:
    # A consulta so cabe na infraestrutura (modelo e adaptador de inclusao) e na migracao.
    # Comentarios e docstrings podem citar a tabela; SQL e o modelo, nao.
    query = re.compile(rf"\b(from|join|update)\s+{VERSIONS_TABLE}\b", re.IGNORECASE)
    found: list[str] = []
    for path in _python_files(PUBLIC_LAYERS):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            uses_sql = (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and query.search(node.value)
            )
            uses_model = isinstance(node, ast.Name | ast.Attribute) and (
                getattr(node, "id", None) == VERSIONS_MODEL
                or getattr(node, "attr", None) == VERSIONS_MODEL
            )
            if uses_sql or uses_model:
                found.append(f"{path.relative_to(SRC)}:{node.lineno}")

    assert found == []


def _python_files(layers: tuple[str, ...]) -> list[Path]:
    return sorted(
        path for layer in layers for path in (SRC / "chat_api" / layer).rglob("*.py")
    )
