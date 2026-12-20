"""Port de emissao da URL assinada de leitura no armazenamento."""

from __future__ import annotations

from typing import Protocol

from files_api.application.ports.upload_url_signer import SignedUrl


class ReadUrlSigner(Protocol):
    """Assina a leitura direta do conteudo no armazenamento (ADR-003 e ADR-015).

    A validade e a do ADR-015, de 15 minutos: depois dela, o armazenamento recusa a URL.
    """

    def sign_read(self, storage_key: str) -> SignedUrl: ...
