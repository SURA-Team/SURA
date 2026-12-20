"""Testes do dominio de cargo (TASK-ORG-004, ADR-020, RN-ORG-78, RN-ORG-106 e RN-ORG-109)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from org_api.domain.job_title import (
    JobTitle,
    JobTitleAlreadyActiveError,
    JobTitleAlreadyInactiveError,
    JobTitleData,
    JobTitleStatus,
    format_job_title_code,
    normalize_job_title_name,
)

CREATED_AT = datetime(2026, 10, 14, 9, 0, tzinfo=UTC)


def _job_title() -> JobTitle:
    return JobTitle.new(
        job_title_id="job-title-1",
        code="CAR-0001",
        data=JobTitleData(name="Recepcionista", description="Atende na recepção."),
        created_at=CREATED_AT,
    )


def test_CodigoTemPrefixoENumeroComQuatroDigitos() -> None:
    assert format_job_title_code(1) == "CAR-0001"
    assert format_job_title_code(42) == "CAR-0042"


def test_CodigoContinuaDepoisDe9999() -> None:
    assert format_job_title_code(9999) == "CAR-9999"
    assert format_job_title_code(10000) == "CAR-10000"


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("Recepcionista", "recepcionista"),
        ("Recepcionista", "  RECEPCIONÍSTA "),
        ("Camareira  Chefe", "camareira chefe"),
        ("Gerente de A&B", "gerente de a&b"),
    ],
)
def test_NomesComOutraCaixaAcentoOuEspacoTemAMesmaChave(first: str, second: str) -> None:
    assert normalize_job_title_name(first) == normalize_job_title_name(second)


def test_NomesDiferentesTemChavesDiferentes() -> None:
    assert normalize_job_title_name("Recepcionista") != normalize_job_title_name("Concierge")


def test_NovoCargoNasceAtivoESemAlteracao() -> None:
    job_title = _job_title()

    assert job_title.status is JobTitleStatus.ACTIVE
    assert job_title.is_active
    assert job_title.created_at == job_title.updated_at == CREATED_AT


def test_ChaveDoNomeDoCargoUsaANormalizacao() -> None:
    assert _job_title().name_key == "recepcionista"


def test_EdicaoTrocaNomeEDescricaoSemMexerNoCodigoNemNaSituacao() -> None:
    later = CREATED_AT + timedelta(hours=1)

    edited = _job_title().with_data(
        JobTitleData(name="Recepcionista Sênior", description=None),
        updated_at=later,
    )

    assert edited.name == "Recepcionista Sênior"
    assert edited.data.description is None
    assert edited.code == "CAR-0001"
    assert edited.status is JobTitleStatus.ACTIVE
    assert edited.updated_at == later
    assert edited.created_at == CREATED_AT


def test_InativarMudaASituacaoEMantemOsDados() -> None:
    later = CREATED_AT + timedelta(hours=1)

    inactive = _job_title().inactivate(updated_at=later)

    assert inactive.status is JobTitleStatus.INACTIVE
    assert not inactive.is_active
    assert inactive.name == "Recepcionista"
    assert inactive.updated_at == later


def test_InativarCargoJaInativoERecusado() -> None:
    inactive = _job_title().inactivate()

    with pytest.raises(JobTitleAlreadyInactiveError):
        inactive.inactivate()


def test_AtivarReativaOCargoInativo() -> None:
    reactivated = _job_title().inactivate().activate()

    assert reactivated.status is JobTitleStatus.ACTIVE


def test_AtivarCargoJaAtivoERecusado() -> None:
    with pytest.raises(JobTitleAlreadyActiveError):
        _job_title().activate()
