"""Avaliador de acesso as pastas (SPEC-002, T007; ADR-054).

Percorre os casos de `tests/support/access_cases.py`, os mesmos do teste de paridade com
o PostgreSQL, e confere a razao da negacao e o *fail closed* (ADR-007).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest
from access_cases import (
    ACCESS_CASES,
    ADMIN,
    FINANCE,
    FINANCE_DEEP_FOLDER,
    FINANCE_FOLDER,
    FINANCE_SUBFOLDER,
    HQ,
    NOW,
    AccessCase,
    emergency,
    grant,
    person,
)

from files_api.domain.access import (
    AccessContext,
    AccessEvaluator,
    DenialReason,
    GrantType,
)
from files_api.domain.file import FileAccessMode, FileContentType, FileRecord, NewFile


def _file(mode: FileAccessMode) -> FileRecord:
    record = FileRecord.create(
        file_id="file-1",
        data=NewFile(
            content_type=FileContentType.PDF,
            size_bytes=10,
            name="Contrato.pdf",
            folder_id=FINANCE_FOLDER.folder_id,
        ),
        uploaded_by_id="user-ana",
        now=NOW,
    )
    return record.with_access_mode(mode, NOW)


SUBFOLDERS = {
    FINANCE_FOLDER.folder_id: frozenset(
        {FINANCE_SUBFOLDER.folder_id, FINANCE_DEEP_FOLDER.folder_id}
    ),
    FINANCE_SUBFOLDER.folder_id: frozenset({FINANCE_DEEP_FOLDER.folder_id}),
}


def evaluate(case: AccessCase):
    evaluator = AccessEvaluator(
        now=NOW, emergency_accesses=case.emergencies, emergency_subfolders=SUBFOLDERS
    )
    if case.file_mode is None:
        return evaluator.folder(case.context, case.folder, case.folder_grants)
    return evaluator.file(
        case.context,
        case.folder,
        _file(case.file_mode),
        case.folder_grants,
        case.file_grants,
    )


@pytest.mark.parametrize("case", ACCESS_CASES, ids=lambda case: case.name)
def test_AvaliadorSegueOsCasosComuns(case: AccessCase) -> None:
    decision = evaluate(case)

    assert decision.allowed is case.expected
    if not case.expected:
        assert decision.reason is DenialReason.FOLDER_ACCESS
        assert decision.unconfirmed is False


def test_AcessoPelaEmergenciaVemMarcadoParaAAuditoria() -> None:
    opened = emergency(FINANCE_FOLDER)

    decision = AccessEvaluator(now=NOW, emergency_accesses=(opened,)).folder(
        ADMIN, FINANCE_FOLDER, ()
    )

    assert decision.allowed is True
    assert decision.emergency == opened


def test_ComDuasEmergenciasValeAQueTerminaPorUltimo() -> None:
    parent = emergency(FINANCE_FOLDER, opened_at=NOW - timedelta(minutes=50))
    own = emergency(FINANCE_SUBFOLDER, opened_at=NOW - timedelta(minutes=5))

    decision = AccessEvaluator(
        now=NOW, emergency_accesses=(parent, own), emergency_subfolders=SUBFOLDERS
    ).folder(ADMIN, FINANCE_SUBFOLDER, ())

    assert decision.emergency == own


def test_SemPerfisAEmergenciaDaPastaMaeDeixaASubpastaSemConfirmacao() -> None:
    decision = AccessEvaluator(
        now=NOW,
        emergency_accesses=(emergency(FINANCE_FOLDER),),
        emergency_subfolders=SUBFOLDERS,
    ).folder(person("user-admin", roles_known=False), FINANCE_SUBFOLDER, ())

    assert decision.allowed is False
    assert decision.unconfirmed is True


def test_AdminComOutroPerfilConcedidoNaoPrecisaDaEmergencia() -> None:
    context = person("user-admin", roles=frozenset({"admin", "auditoria"}))

    decision = AccessEvaluator(now=NOW).folder(
        context, FINANCE_FOLDER, (grant(GrantType.ROLE, role_code="auditoria"),)
    )

    assert decision.allowed is True
    assert decision.emergency is None


def test_SoOsResponsaveisDaUnidadeDonaGeremOAcesso() -> None:
    evaluator = AccessEvaluator(now=NOW, emergency_accesses=(emergency(FINANCE_FOLDER),))

    assert evaluator.can_manage(
        person("user-ana", managed_property_sectors=frozenset({(HQ, FINANCE)})), FINANCE_FOLDER
    )
    # A Diretoria e a emergencia acessam, mas nao gerem (contrato, `getFolderAccess`).
    assert not evaluator.can_manage(person("user-diretoria", has_read_all=True), FINANCE_FOLDER)
    assert not evaluator.can_manage(ADMIN, FINANCE_FOLDER)
    assert not evaluator.can_manage(
        person("user-gerente-sede", managed_properties=frozenset({HQ})), FINANCE_FOLDER
    )


class TestFailClosed:
    """O que nao pode ser confirmado e negado; a abertura direta responde 503 (R13)."""

    def test_SemResponsabilidadesANegacaoFicaSemConfirmacao(self) -> None:
        context = person("user-ana", managers_known=False)

        decision = AccessEvaluator(now=NOW).folder(context, FINANCE_FOLDER, ())

        assert decision.allowed is False
        assert decision.unconfirmed is True

    def test_SemPerfisAConcessaoPorPerfilFicaSemConfirmacao(self) -> None:
        context = person(roles_known=False)

        decision = AccessEvaluator(now=NOW).folder(
            context, FINANCE_FOLDER, (grant(GrantType.ROLE, role_code="auditoria"),)
        )

        assert decision.allowed is False
        assert decision.unconfirmed is True

    def test_SemVinculoAConcessaoPorUnidadeFicaSemConfirmacao(self) -> None:
        context = person(link_known=False)

        decision = AccessEvaluator(now=NOW).folder(
            context, FINANCE_FOLDER, (grant(GrantType.PROPERTY, property_id=HQ),)
        )

        assert decision.allowed is False
        assert decision.unconfirmed is True

    def test_SemPerfisAEmergenciaVigenteFicaSemConfirmacao(self) -> None:
        context = AccessContext(user_id="user-admin", roles_known=False)

        decision = AccessEvaluator(
            now=NOW, emergency_accesses=(emergency(FINANCE_FOLDER),)
        ).folder(context, FINANCE_FOLDER, ())

        assert decision.allowed is False
        assert decision.unconfirmed is True

    def test_FonteForaQueNaoMudariaNadaNaoImpedeANegacao(self) -> None:
        # Sem perfis, mas sem concessao por perfil nem emergencia: a negacao e certa.
        context = person(roles_known=False)

        decision = AccessEvaluator(now=NOW).folder(context, FINANCE_FOLDER, ())

        assert decision.allowed is False
        assert decision.unconfirmed is False

    def test_ConcessaoVencidaNaoTornaANegacaoIncerta(self) -> None:
        context = person(roles_known=False)
        retirada = replace(
            grant(GrantType.ROLE, role_code="auditoria"),
            revoked_at=NOW - timedelta(minutes=1),
        )

        decision = AccessEvaluator(now=NOW).folder(context, FINANCE_FOLDER, (retirada,))

        assert decision.unconfirmed is False
