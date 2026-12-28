"""Evento de seguranca da quarentena (ADR-023 e ADR-008).

O evento registra o fato, o usuario e o motivo, e nunca o arquivo: nenhum campo
carrega o conteudo, o nome nem a chave do objeto no armazenamento.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from files_api.domain.file import RejectionReason

# Acao registrada quando o arquivo e removido por reprovacao ou ausencia de resultado
# da varredura antimalware.
FILE_REMOVED_BY_SCAN = "file_removed_by_scan"


@dataclass(frozen=True, slots=True)
class FileSecurityEvent:
    file_id: str
    user_id: str
    reason: RejectionReason
    occurred_at: datetime
    action: str = FILE_REMOVED_BY_SCAN
