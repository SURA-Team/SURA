"""Conversao de HEIC para JPEG sem metadados (ADR-015)."""

from __future__ import annotations

import pytest
from image_samples import heic_with_gps, jpeg, open_image, png_with_alpha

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
