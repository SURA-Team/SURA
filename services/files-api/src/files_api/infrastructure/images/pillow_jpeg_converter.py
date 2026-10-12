"""Conversao de imagem para JPEG com Pillow e pillow-heif (ADR-015).

O ADR-015 preve a biblioteca de conversao no Servico de Arquivos. O JPEG e gravado a
partir dos pixels, sem EXIF, perfil ICC nem outros metadados: a geolocalizacao da
foto do celular nao chega ao conteudo servido. A orientacao do EXIF e aplicada antes,
para que a foto nao apareca girada depois que o EXIF for descartado.
"""

from __future__ import annotations

import io
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from files_api.application.errors import ImageNotConvertibleError

# O ADR-015 nao fixa a qualidade; 90 e o padrao desta implementacao.
JPEG_QUALITY = 90

register_heif_opener()


class PillowJpegConverter:
    """Le HEIC e os demais formatos do Pillow e grava JPEG sem metadados."""

    def to_jpeg(self, content: bytes) -> bytes:
        try:
            # Imagem grande demais para o processamento vira erro, e nao aviso.
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(content)) as image:
                    upright = ImageOps.exif_transpose(image)
                    pixels = upright.convert("RGB")
        except (
            UnidentifiedImageError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
            OSError,
            ValueError,
        ) as exc:
            raise ImageNotConvertibleError from exc

        output = io.BytesIO()
        pixels.save(output, format="JPEG", quality=JPEG_QUALITY)
        return output.getvalue()
