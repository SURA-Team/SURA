"""Conversao de imagem para JPEG com Pillow e pillow-heif (ADR-015).

O ADR-015 preve a biblioteca de conversao no Servico de Arquivos. O JPEG e gravado a
partir dos pixels, sem EXIF, perfil ICC nem outros metadados: a geolocalizacao da
foto do celular nao chega ao conteudo servido. A orientacao do EXIF e aplicada antes,
para que a foto nao apareca girada depois que o EXIF for descartado.

Pelo mesmo motivo, as cores sao convertidas para sRGB antes de o perfil ICC ser
descartado: fotos de iPhone costumam vir em Display P3, e sem a conversao o JPEG sem
perfil seria lido como sRGB, com as cores desbotadas.
"""

from __future__ import annotations

import io
import warnings

from PIL import Image, ImageCms, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from files_api.application.errors import ImageNotConvertibleError

# O ADR-015 nao fixa a qualidade; 90 e o padrao desta implementacao.
JPEG_QUALITY = 90

register_heif_opener()

_SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))


class PillowJpegConverter:
    """Le HEIC e os demais formatos do Pillow e grava JPEG sem metadados."""

    def to_jpeg(self, content: bytes) -> bytes:
        try:
            # Imagem grande demais para o processamento vira erro, e nao aviso.
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(content)) as image:
                    icc_profile = image.info.get("icc_profile")
                    upright = ImageOps.exif_transpose(image)
                    pixels = _to_srgb(upright.convert("RGB"), icc_profile)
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


def _to_srgb(pixels: Image.Image, icc_profile: bytes | None) -> Image.Image:
    """Converte os pixels do perfil embutido para sRGB; sem perfil, ja sao sRGB."""

    if not icc_profile:
        return pixels
    try:
        source = ImageCms.ImageCmsProfile(io.BytesIO(icc_profile))
        converted = ImageCms.profileToProfile(pixels, source, _SRGB, outputMode="RGB")
    # Perfil ilegivel ou incompativel com RGB (por exemplo, CMYK): a imagem continua
    # sendo convertida, so sem o ajuste de cor.
    except (ImageCms.PyCMSError, OSError, ValueError):
        return pixels
    return converted if converted is not None else pixels
