"""Imagens geradas nos testes, sem arquivo binario versionado."""

from __future__ import annotations

import io

from PIL import ExifTags, Image
from pillow_heif import register_heif_opener

register_heif_opener()


def heic_with_gps(width: int = 64, height: int = 32, orientation: int = 1) -> bytes:
    """HEIC com fabricante, orientacao e geolocalizacao no EXIF."""

    exif = Image.Exif()
    exif[ExifTags.Base.Make] = "SURA-Teste"
    exif[ExifTags.Base.Orientation] = orientation
    gps = exif.get_ifd(ExifTags.IFD.GPSInfo)
    gps[ExifTags.GPS.GPSLatitudeRef] = "S"
    gps[ExifTags.GPS.GPSLatitude] = (25.0, 25.0, 0.0)

    return _encode(Image.new("RGB", (width, height), (200, 30, 30)), "HEIF", exif=exif.tobytes())


def jpeg(width: int = 16, height: int = 16) -> bytes:
    return _encode(Image.new("RGB", (width, height), (30, 30, 200)), "JPEG")


def png_with_alpha(width: int = 16, height: int = 16) -> bytes:
    return _encode(Image.new("RGBA", (width, height), (30, 200, 30, 128)), "PNG")


def open_image(content: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(content))
    image.load()
    return image


def _encode(image: Image.Image, image_format: str, **params: object) -> bytes:
    output = io.BytesIO()
    image.save(output, format=image_format, **params)
    return output.getvalue()
