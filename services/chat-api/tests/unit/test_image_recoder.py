"""Recodificacao da imagem da previa e cache em memoria (SPEC-032, T034; cenario 2.1, R8)."""

from __future__ import annotations

import io
import struct
import zlib

import pytest
from PIL import Image

from chat_api.domain.link_preview import ImageRejectedError
from chat_api.infrastructure.link_preview.image_memory_cache import ImageMemoryCache
from chat_api.infrastructure.link_preview.pillow_image_recoder import PillowImageRecoder

RECODER = PillowImageRecoder()


def _encode(image: Image.Image, fmt: str, **options) -> bytes:
    output = io.BytesIO()
    image.save(output, format=fmt, **options)
    return output.getvalue()


def _open(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data))
    image.load()
    return image


def _assert_clean_jpeg(data: bytes, max_side: int = 800) -> Image.Image:
    image = _open(data)
    assert image.format == "JPEG"
    assert image.mode == "RGB"
    assert max(image.size) <= max_side
    assert "exif" not in image.info
    assert "icc_profile" not in image.info
    assert not image.getexif()
    return image


def test_jpeg_grande_vira_jpeg_de_ate_800_pixels_sem_exif() -> None:
    exif = Image.Exif()
    exif[0x010F] = "Fabricante"  # Make
    exif[0x8825] = {2: (1.0, 2.0, 3.0)}  # GPS
    source = _encode(
        Image.new("RGB", (2000, 1000), (200, 10, 10)), "JPEG", exif=exif.tobytes()
    )
    assert _open(source).getexif()

    image = _assert_clean_jpeg(RECODER.recode(source))

    assert image.size == (800, 400)


def test_imagem_pequena_nao_e_ampliada() -> None:
    image = _assert_clean_jpeg(RECODER.recode(_encode(Image.new("RGB", (40, 30)), "PNG")))

    assert image.size == (40, 30)


def test_orientacao_do_exif_e_aplicada() -> None:
    exif = Image.Exif()
    exif[0x0112] = 6  # girada 90 graus
    source = _encode(Image.new("RGB", (400, 200), (0, 0, 255)), "JPEG", exif=exif.tobytes())

    image = _assert_clean_jpeg(RECODER.recode(source))

    assert image.size == (200, 400)


def test_png_com_transparencia_fica_sobre_fundo_branco() -> None:
    source = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    source.paste((255, 0, 0, 255), (0, 0, 50, 100))

    image = _assert_clean_jpeg(RECODER.recode(_encode(source, "PNG")))

    right = image.getpixel((90, 50))
    left = image.getpixel((10, 50))
    assert all(channel > 240 for channel in right)
    assert left[0] > 200 and left[1] < 60 and left[2] < 60


def test_gif_animado_usa_o_primeiro_quadro() -> None:
    frames = [Image.new("RGB", (60, 60), color) for color in ((0, 200, 0), (0, 0, 200))]
    source = _encode(frames[0], "GIF", save_all=True, append_images=frames[1:], duration=100)
    assert getattr(_open(source), "n_frames", 1) == 2

    image = _assert_clean_jpeg(RECODER.recode(source))

    _red, green, blue = image.getpixel((30, 30))
    assert green > 150 and blue < 80


def test_webp_vira_jpeg() -> None:
    source = _encode(Image.new("RGB", (1600, 1600), (10, 10, 10)), "WEBP")

    assert _assert_clean_jpeg(RECODER.recode(source)).size == (800, 800)


@pytest.mark.parametrize(
    "data",
    [
        b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        b"<!DOCTYPE html><html><body>nao sou imagem</body></html>",
        b"",
        b"\xff\xd8\xff\xe0 truncado",
    ],
    ids=["svg", "html-com-extensao-de-imagem", "vazio", "jpeg-truncado"],
)
def test_recusa_o_que_nao_e_imagem_aceita(data: bytes) -> None:
    with pytest.raises(ImageRejectedError):
        RECODER.recode(data)


def test_recusa_outro_formato_de_imagem() -> None:
    with pytest.raises(ImageRejectedError):
        RECODER.recode(_encode(Image.new("RGB", (10, 10)), "BMP"))


def _png_header_only(width: int, height: int) -> bytes:
    """PNG com o cabecalho de uma imagem enorme e sem os pixels."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", b"") + chunk(
        b"IEND", b""
    )


def test_recusa_imagem_acima_de_40_milhoes_de_pixels_antes_de_abrir() -> None:
    with pytest.raises(ImageRejectedError):
        RECODER.recode(_png_header_only(8000, 5001))
    with pytest.raises(ImageRejectedError):
        RECODER.recode(_png_header_only(100_000, 100_000))


def test_cache_guarda_por_10_minutos() -> None:
    now = [1000.0]
    cache = ImageMemoryCache(clock=lambda: now[0])
    cache.put("a", b"x" * 10)

    now[0] += 599
    assert cache.get("a") == b"x" * 10
    now[0] += 1
    assert cache.get("a") is None
    assert cache.total_bytes == 0


def test_cache_respeita_o_limite_de_bytes_tirando_o_mais_antigo() -> None:
    cache = ImageMemoryCache(max_bytes=100, clock=lambda: 0.0)
    cache.put("a", b"a" * 40)
    cache.put("b", b"b" * 40)
    assert cache.get("a") is not None  # "a" passa a ser a usada mais recente
    cache.put("c", b"c" * 40)

    assert cache.get("b") is None
    assert cache.get("a") is not None
    assert cache.get("c") is not None
    assert cache.total_bytes == 80

    cache.put("grande", b"g" * 101)
    assert cache.get("grande") is None
    assert cache.total_bytes == 80


def test_cache_padrao_e_10_minutos_e_32_mb() -> None:
    cache = ImageMemoryCache(clock=lambda: 0.0)
    cache.put("a", b"x" * (32 * 1024 * 1024))
    assert cache.total_bytes == 32 * 1024 * 1024
    cache.put("b", b"y")
    assert cache.get("a") is None
