"""A concessao e a retirada valem na consulta seguinte (SPEC-002, T060; SC-002).

Os casos de uso rodam sobre os repositorios SQL, com Usuarios e Estrutura falsos. Nao ha
cache: cada consulta pergunta de novo as duas fontes e le as concessoes do banco.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from folder_harness import (
    AUDITOR,
    CID,
    FIN_MANAGER,
    HOTEL,
    HQ,
    HR,
    FolderHarness,
    individual,
    principal,
    role,
    unit,
)

from files_api.application.errors import FolderAccessDeniedError
from files_api.application.file_search_service import FileSearchCriteria
from files_api.application.ports.user_access_directory import OfficialLink


def _sees(harness: FolderHarness, folder_id: str, file_id: str = "file-1") -> bool:
    """Lista, busca, pasta e arquivo respondem a mesma coisa, ou o teste falha."""

    person = principal(AUDITOR)
    listed = harness.folder_service.list(person, None, None, 1, 20, CID)
    found = harness.search.search(person, FileSearchCriteria(), CID)
    answers = {
        folder_id in {view.folder.folder_id for view in listed.page.items},
        file_id in {view.record.file_id for view in found.items},
    }
    for read in (
        lambda: harness.folder_service.get(person, folder_id, CID),
        lambda: harness.query.get(person, file_id, CID),
    ):
        try:
            read()
            answers.add(True)
        except FolderAccessDeniedError:
            answers.add(False)
    assert len(answers) == 1, "as leituras discordam sobre o acesso"
    return answers.pop()


@pytest.fixture
def folder_id(harness: FolderHarness) -> str:
    created = harness.create_folder("Notas fiscais").folder.folder_id
    harness.put_file(created)
    return created


@pytest.mark.parametrize(
    "data", [role("auditoria"), unit(HQ), unit(HQ, HR)], ids=["perfil", "propriedade", "setor"]
)
def test_ConcessaoERetiradaValemNaConsultaSeguinte(
    harness: FolderHarness, folder_id: str, data
) -> None:
    manager = principal(FIN_MANAGER)
    assert _sees(harness, folder_id) is False

    grant = harness.grants.create_folder_grant(manager, folder_id, data, CID).grant
    assert _sees(harness, folder_id) is True

    harness.grants.delete_folder_grant(manager, folder_id, grant.grant_id, CID)
    assert _sees(harness, folder_id) is False


def test_AcessoIndividualValeAteOVencimentoSemAcaoManual(
    harness: FolderHarness, folder_id: str
) -> None:
    expires_at = harness.now + timedelta(minutes=2)
    data = individual(AUDITOR, "Conferencia do fechamento", expires_at)
    harness.grants.create_folder_grant(principal(FIN_MANAGER), folder_id, data, CID)

    assert _sees(harness, folder_id) is True
    harness.advance(timedelta(minutes=2))
    assert _sees(harness, folder_id) is False


def test_MudancaDeVinculoEDePerfilValeNaConsultaSeguinte(
    harness: FolderHarness, folder_id: str
) -> None:
    """Nada do acesso fica replicado no files-api: a origem muda, o acesso muda."""

    manager = principal(FIN_MANAGER)
    harness.grants.create_folder_grant(manager, folder_id, unit(HQ, HR), CID)
    assert _sees(harness, folder_id) is True

    harness.users.links[AUDITOR] = OfficialLink(HOTEL, None)
    assert _sees(harness, folder_id) is False

    harness.grants.create_folder_grant(manager, folder_id, role("auditoria"), CID)
    assert _sees(harness, folder_id) is True
    harness.users.roles[AUDITOR] = frozenset()
    assert _sees(harness, folder_id) is False


def test_CadaConsultaPerguntaDeNovoAsFontes(harness: FolderHarness, folder_id: str) -> None:
    person = principal(AUDITOR)
    harness.users.calls.clear()
    harness.organization.calls.clear()

    for _ in range(2):
        harness.search.search(person, FileSearchCriteria(), CID)

    assert harness.users.calls.count(f"roles:{AUDITOR}") == 2
    assert harness.users.calls.count(f"link:{AUDITOR}") == 2
    assert harness.organization.calls.count(f"managed:{AUDITOR}") == 2
