"""Operacoes internas so respondem no ambiente local, ate a autenticacao entre servicos."""

from __future__ import annotations

import pytest
from files_contract_support import ContractContext

from files_api.api.dependencies import get_files_settings
from files_api.main import app
from files_api.settings import load_files_settings


def _use_environment(env: str) -> None:
    settings = load_files_settings({"SURA_ENV": env})
    app.dependency_overrides[get_files_settings] = lambda: settings


@pytest.mark.parametrize("env", ["development", "homologacao", "production"])
def test_ForaDoAmbienteLocalRespondemComoRotaInexistente(api: ContractContext, env: str) -> None:
    file_id = api.create().json()["data"]["fileId"]
    _use_environment(env)
    api.resolver.calls.clear()

    responses = [api.read_url(file_id), api.link(file_id), api.unlink(file_id)]

    assert [response.status_code for response in responses] == [404, 404, 404]
    # A Auth API nem e consultada.
    assert api.resolver.calls == []
    assert not api.repository.has_links(file_id)


@pytest.mark.parametrize("env", ["local", "test"])
def test_NoAmbienteLocalRespondem(api: ContractContext, env: str) -> None:
    file_id = api.create().json()["data"]["fileId"]
    _use_environment(env)

    assert api.link(file_id).status_code == 204
    assert api.read_url(file_id).status_code == 409


def test_CriacaoDoRegistroNaoDependeDoAmbiente(api: ContractContext) -> None:
    _use_environment("production")

    assert api.create().status_code == 201


def test_DetalheEPreVisualizacaoNaoDependemDoAmbiente(api: ContractContext) -> None:
    # Sao operacoes publicas, com a permissao do proprio usuario (TASK-ARQ-003).
    file_id = api.create().json()["data"]["fileId"]
    _use_environment("production")

    assert api.get_file(file_id).status_code == 200
    assert api.preview_url(file_id).status_code == 409
