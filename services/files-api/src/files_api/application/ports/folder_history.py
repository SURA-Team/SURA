"""Port de leitura do historico funcional das pastas (ADR-029; SPEC-002, FR-016).

A gravacao acontece no `FolderRepository`, na mesma transacao da alteracao.
"""

from __future__ import annotations

from typing import Protocol

from files_api.domain.folder import FolderHistoryEntry


class FolderHistory(Protocol):
    def list_history(self, folder_id: str) -> tuple[FolderHistoryEntry, ...]:
        """Itens da pasta e dos arquivos dela, do mais antigo ao mais recente."""
        ...
