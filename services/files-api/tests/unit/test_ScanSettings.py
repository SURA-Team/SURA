"""Escolha da varredura antimalware por configuracao (TASK-ARQ-002, ADR-021)."""

from __future__ import annotations

from pathlib import Path

import pytest

from files_api.settings import load_files_settings

MONOREPO_ROOT = Path(__file__).resolve().parents[4]


def test_SemVariavelNenhumaVarreduraEstaConfigurada() -> None:
    settings = load_files_settings({})

    assert settings.scan_backend == ""
    assert settings.simulated_scan_result == "approve"


@pytest.mark.parametrize("env", ["local", "test", "LOCAL"])
def test_VarreduraSimuladaEAceitaNoAmbienteLocal(env: str) -> None:
    settings = load_files_settings({"SURA_ENV": env, "FILES_SCAN_BACKEND": "simulated"})

    assert settings.scan_backend == "simulated"


# Criterio: nenhum arquivo de configuracao de homologacao ou producao seleciona a
# implementacao simulada. A configuracao recusa a combinacao em qualquer ambiente
# que nao seja o local, e o servico nao sobe.


@pytest.mark.parametrize("env", ["development", "homologacao", "hml", "production", "prd"])
def test_VarreduraSimuladaERecusadaForaDoAmbienteLocal(env: str) -> None:
    with pytest.raises(ValueError, match="simulated"):
        load_files_settings(
            {
                "SURA_ENV": env,
                "FILES_SCAN_BACKEND": "simulated",
                "SERVICE_CLIENT_SECRET": "segredo-de-teste",
            }
        )


def test_ImplantacaoNaoSelecionaAVarreduraSimulada() -> None:
    deployment_files = [
        MONOREPO_ROOT / ".github/workflows/cd.yml",
        *sorted((MONOREPO_ROOT / "infra/docker").glob("*.Dockerfile")),
    ]

    for path in deployment_files:
        assert "simulated" not in path.read_text(encoding="utf-8"), path


def test_BackendDeVarreduraDesconhecidoERecusado() -> None:
    with pytest.raises(ValueError, match="FILES_SCAN_BACKEND"):
        load_files_settings({"FILES_SCAN_BACKEND": "clamav"})


def test_ResultadoSimuladoDesconhecidoERecusado() -> None:
    with pytest.raises(ValueError, match="FILES_SCAN_SIMULATED_RESULT"):
        load_files_settings({"FILES_SCAN_SIMULATED_RESULT": "talvez"})


def test_BucketDeQuarentenaPrecisaSerDiferenteDoDeArquivos() -> None:
    with pytest.raises(ValueError, match="S3_BUCKET_QUARENTENA"):
        load_files_settings(
            {"S3_BUCKET_ARQUIVOS": "sura-arquivos", "S3_BUCKET_QUARENTENA": "sura-arquivos"}
        )
