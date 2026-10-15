"""Port de emissao da URL assinada de escrita no armazenamento."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SignedUrl:
    """URL assinada e o fim da validade dela, em UTC."""

    url: str
    expires_at: datetime


class UploadUrlSigner(Protocol):
    """Assina o envio direto do binario ao armazenamento (ADR-003 e ADR-015).

    A assinatura fixa o tipo e o tamanho declarados: um envio com outro tamanho ou
    outro `Content-Type` e recusado pelo proprio armazenamento.
    """

    def sign_upload(self, storage_key: str, content_type: str, size_bytes: int) -> SignedUrl: ...
