"""Inspecao do conteudo real da imagem pelos bytes, com Pillow (ADR-023).

O formato vem da assinatura do arquivo (os primeiros bytes), e nao da extensao nem do
`Content-Type` declarado. So o cabecalho e lido: as dimensoes sao conhecidas antes de
decodificar os pixels, o que protege a memoria contra imagem de dimensoes absurdas.
"""

from __future__ import annotations

import io
import warnings

from PIL import Image, UnidentifiedImageError
from pillow_heif import register_heif_opener

from files_api.application.ports.content_inspector import ContentInspection
from files_api.domain.file import FileContentType

register_heif_opener()

# Formatos do Pillow aceitos no envio (ADR-015). O pillow-heif identifica o HEIC como
# "HEIF"; AVIF e outros formatos do mesmo conteiner nao sao aceitos.
_ACCEPTED_FORMATS = {
    "JPEG": FileContentType.JPEG,
    "PNG": FileContentType.PNG,
    "WEBP": FileContentType.WEBP,
    "HEIF": FileContentType.HEIC,
}


class PillowContentInspector:
    def inspect(self, content: bytes) -> ContentInspection:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(content)) as image:
                    image_format = image.format
                    width, height = image.size
        except (Image.DecompressionBombError, Image.DecompressionBombWarning):
            return ContentInspection(content_type=None, dimensions_exceeded=True)
        except (UnidentifiedImageError, OSError, ValueError):
            return ContentInspection(content_type=None)

        return ContentInspection(
            content_type=_ACCEPTED_FORMATS.get(image_format or ""),
            width=width,
            height=height,
        )
