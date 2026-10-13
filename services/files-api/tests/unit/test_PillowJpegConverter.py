"""Conversao de HEIC para JPEG sem metadados (ADR-015)."""

from __future__ import annotations

import io

import pytest
from image_samples import heic_with_gps, jpeg, open_image, png_with_alpha
from PIL import Image, ImageCms

from files_api.application.errors import ImageNotConvertibleError
from files_api.infrastructure.images import PillowJpegConverter

converter = PillowJpegConverter()


def test_HeicViraJpeg() -> None:
    heic = heic_with_gps()
    assert heic[4:12] == b"ftypheic"

    result = open_image(converter.to_jpeg(heic))

    assert result.format == "JPEG"
    assert result.size == (64, 32)


def test_JpegConvertidoNaoLevaExifNemGeolocalizacao() -> None:
    source = open_image(heic_with_gps())
    assert source.getexif().get_ifd(0x8825), "a amostra precisa ter GPS"

    result = open_image(converter.to_jpeg(heic_with_gps()))

    assert "exif" not in result.info
    assert "icc_profile" not in result.info
    assert dict(result.getexif()) == {}


def test_OrientacaoEAplicadaAntesDeDescartarOExif() -> None:
    # Orientacao 6: a foto foi tirada com o celular em pe e precisa girar 90 graus.
    result = open_image(converter.to_jpeg(heic_with_gps(64, 32, orientation=6)))

    assert result.size == (32, 64)


def test_ConverterDeNovoUmJpegEPossivel() -> None:
    # Retentativa depois de o JPEG ja ter substituido o HEIC no armazenamento.
    assert open_image(converter.to_jpeg(jpeg())).format == "JPEG"


def test_TransparenciaViraRgb() -> None:
    assert open_image(converter.to_jpeg(png_with_alpha())).mode == "RGB"


@pytest.mark.parametrize("content", [b"", b"nao e imagem", b"ftypheic" + b"\x00" * 64])
def test_ConteudoQueNaoEImagemERecusado(content: bytes) -> None:
    with pytest.raises(ImageNotConvertibleError):
        converter.to_jpeg(content)


def _png_with_icc(icc_profile: bytes, color: tuple[int, int, int]) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (8, 8), color).save(output, format="PNG", icc_profile=icc_profile)
    return output.getvalue()


def test_PerfilDeCorEConvertidoParaSrgbAntesDeSerDescartado(monkeypatch) -> None:
    # Ponto 4 da revisao: a foto em Display P3 precisa virar sRGB, e nao so perder o
    # perfil. A transformacao recebe o perfil embutido e devolve os pixels em sRGB.
    srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    received: list[bytes] = []
    original = ImageCms.profileToProfile

    def spy(image, source, target, **kwargs):
        received.append(source.tobytes())
        return original(image, source, target, **kwargs)

    monkeypatch.setattr(ImageCms, "profileToProfile", spy)

    result = open_image(converter.to_jpeg(_png_with_icc(srgb, (200, 30, 30))))

    assert received == [srgb]
    assert "icc_profile" not in result.info
    red, green, blue = result.getpixel((4, 4))
    assert abs(red - 200) <= 3 and abs(green - 30) <= 3 and abs(blue - 30) <= 3


def test_PerfilDeCorIlegivelNaoImpedeAConversao() -> None:
    result = open_image(converter.to_jpeg(_png_with_icc(b"nao e um perfil icc", (30, 30, 200))))

    assert result.format == "JPEG"
    assert "icc_profile" not in result.info
