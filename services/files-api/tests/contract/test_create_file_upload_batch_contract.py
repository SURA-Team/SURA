"""`uploadBatchId` do `createFile` (SPEC-040, T097; contrato de Arquivos, `CreateFileInput`).

Campo opcional, gerado pelo aplicativo ao confirmar o envio, que agrupa os avisos de
verificacao do mesmo envio (D17).
"""

from __future__ import annotations

from typing import Any

import pytest
from files_contract_support import ContractContext

BATCH_ID = "7D4F0A62-1B8E-4C55-9A3E-2F1C0D9B8E71"


def test_EnvioEGuardadoNoRegistroEmMinusculas(api: ContractContext) -> None:
    response = api.create(purpose="general", uploadBatchId=BATCH_ID)

    assert response.status_code == 201
    # O campo nao volta na resposta, que segue `FileUpload`.
    assert "uploadBatchId" not in response.json()["data"]
    record = api.repository.get_by_id(response.json()["data"]["fileId"])
    assert record.upload_batch_id == BATCH_ID.lower()


def test_SemEnvioORegistroFicaSemGrupo(api: ContractContext) -> None:
    response = api.create(purpose="general")

    assert response.status_code == 201
    record = api.repository.get_by_id(response.json()["data"]["fileId"])
    assert record.upload_batch_id is None


@pytest.mark.parametrize("value", ["envio-1", "", 123, "7d4f0a62-1b8e-4c55-9a3e"])
def test_EnvioForaDoFormatoRetorna400(api: ContractContext, value: Any) -> None:
    response = api.create(purpose="general", uploadBatchId=value)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"] == {"field": "uploadBatchId"}
