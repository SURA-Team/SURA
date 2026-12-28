"""Conferencia e recodificacao da imagem da previa com o Pillow (SPEC-032, T055; R8).

- tipo reconhecido pelo conteudo, e nao pelo `Content-Type`: so JPEG, PNG, GIF (o
  primeiro quadro) e WebP; SVG, HTML e qualquer outro tipo sao recusados;
- limite de 40 milhoes de pixels conferido pelo cabecalho, antes de decodificar;
- corrigida pela orientacao, reduzida ate 800 pixels no maior lado, transparencia sobre
  fundo branco;
- JPEG com qualidade 80, montado numa imagem nova: sem EXIF, ICC nem outro metadado.
"""

from __future__ import annotations

import io
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

from chat_api.domain.link_preview import ImageRejectedError

ACCEPTED_FORMATS = ("JPEG", "PNG", "GIF", "WEBP")
MAX_PIXELS = 40_000_000
MAX_SIDE = 800
JPEG_QUALITY = 80
_WHITE = (255, 255, 255)


class PillowImageRecoder:
    """`ImageRecoder` com o Pillow."""

    def __init__(
        self,
        *,
        max_pixels: int = MAX_PIXELS,
        max_side: int = MAX_SIDE,
        quality: int = JPEG_QUALITY,
    ) -> None:
        self._max_pixels = max_pixels
        self._max_side = max_side
        self._quality = quality

    def recode(self, data: bytes) -> bytes:
        try:
            with warnings.catch_warnings():
                # O aviso de bomba de descompressao do Pillow vira recusa.
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(data), formats=ACCEPTED_FORMATS) as source:
                    width, height = source.size
                    if width <= 0 or height <= 0 or width * height > self._max_pixels:
                        raise ImageRejectedError("Imagem grande demais.")
                    source.seek(0)
                    frame = ImageOps.exif_transpose(source)
                    return self._encode(frame)
        except ImageRejectedError:
            raise
        except (
            UnidentifiedImageError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
            OSError,
            ValueError,
            SyntaxError,
            EOFError,
        ) as exc:
            raise ImageRejectedError("Imagem invalida.") from exc

    def _encode(self, frame: Image.Image) -> bytes:
        frame.thumbnail((self._max_side, self._max_side), Image.Resampling.LANCZOS)
        rgba = frame.convert("RGBA")
        canvas = Image.new("RGB", rgba.size, _WHITE)
        canvas.paste(rgba, mask=rgba.getchannel("A"))
        output = io.BytesIO()
        canvas.save(output, format="JPEG", quality=self._quality, optimize=True)
        return output.getvalue()
