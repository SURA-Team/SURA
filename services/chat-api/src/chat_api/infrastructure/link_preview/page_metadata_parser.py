"""Leitura dos dados da pagina para a previa (SPEC-032, T054; pesquisa R7).

Com o `html.parser` da biblioteca padrao, so ate o fim do `<head>` (ou o comeco do
`<body>`). Ordem de preferencia:

- titulo: `og:title`, `twitter:title`, `<title>`;
- descricao: `og:description`, `twitter:description`, `<meta name="description">`;
- imagem: `og:image` (ou `og:image:secure_url`), `twitter:image`, resolvida contra o
  endereco final; so `http` e `https`;
- nome do site: `og:site_name`; sem ele, o nome do servidor do endereco final.

Codificacao: a do `Content-Type`; sem ela, a do `<meta charset>`; sem as duas, UTF-8 com
substituicao dos bytes invalidos. As entidades HTML sao decodificadas pelo `html.parser`;
a limpeza e os cortes sao os do dominio (`chat_api.domain.link_preview`).
"""

from __future__ import annotations

import codecs
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from chat_api.domain.link_preview import (
    URL_MAX_LENGTH,
    PageMetadata,
    clean_description,
    clean_site_name,
    clean_title,
)

_TITLE_KEYS = ("og:title", "twitter:title")
_DESCRIPTION_KEYS = ("og:description", "twitter:description", "description")
_IMAGE_KEYS = ("og:image", "og:image:secure_url", "twitter:image")
_SITE_NAME_KEY = "og:site_name"
_META_KEYS = frozenset((*_TITLE_KEYS, *_DESCRIPTION_KEYS, *_IMAGE_KEYS, _SITE_NAME_KEY))

# `<meta charset="...">` e `<meta http-equiv="Content-Type" content="...; charset=...">`,
# procurados nos primeiros bytes, como faz o navegador.
_CHARSET_SNIFF_BYTES = 4096
_META_CHARSET = re.compile(rb"""<meta[^>]+charset\s*=\s*["']?\s*([A-Za-z0-9._:-]+)""", re.IGNORECASE)


class _StopReading(Exception):
    """O `<head>` acabou: o resto da pagina nao e lido."""


class _HeadReader(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.title_parts: list[str] = []
        self._in_title = False
        self._title_done = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "body":
            raise _StopReading
        if tag == "title" and not self._title_done:
            self._in_title = True
            return
        if tag != "meta":
            return
        values = {name.lower(): (value or "") for name, value in attrs}
        key = (values.get("property") or values.get("name") or "").strip().lower()
        content = values.get("content")
        if key in _META_KEYS and content and content.strip() and key not in self.meta:
            self.meta[key] = content

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title" and self._in_title:
            self._in_title = False
            self._title_done = True
        elif tag == "head":
            raise _StopReading

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)


def _known_encoding(label: str | None) -> str | None:
    if not label:
        return None
    try:
        info = codecs.lookup(label.strip().strip("\"'"))
    except LookupError:
        return None
    # So codificacao de texto: `base64`, `hex`, `zlib`, `rot13` e afins levantariam
    # `LookupError` no `decode`, e o `idna` nao aceita `errors="replace"`.
    if not getattr(info, "_is_text_encoding", True) or info.name == "idna":
        return None
    return info.name


def decode_page(body: bytes, header_charset: str | None) -> str:
    """Texto da pagina pela codificacao do cabecalho, do `meta charset` ou UTF-8."""

    encoding = _known_encoding(header_charset)
    if encoding is None:
        match = _META_CHARSET.search(body[:_CHARSET_SNIFF_BYTES])
        if match:
            encoding = _known_encoding(match.group(1).decode("ascii", "replace"))
    try:
        return body.decode(encoding or "utf-8", errors="replace")
    except (LookupError, UnicodeError):
        return body.decode("utf-8", errors="replace")


def _first(meta: dict[str, str], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        if key in meta:
            return meta[key]
    return None


def _image_url(raw: str | None, final_url: str) -> str | None:
    if raw is None:
        return None
    try:
        absolute = urljoin(final_url, raw.strip())
        parts = urlsplit(absolute)
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return None
    if len(absolute) > URL_MAX_LENGTH or any(char.isspace() for char in absolute):
        return None
    return absolute


def _host_of(final_url: str) -> str | None:
    try:
        return urlsplit(final_url).hostname
    except ValueError:
        return None


def parse_page_metadata(
    body: bytes, *, final_url: str, header_charset: str | None = None
) -> PageMetadata:
    """Dados da pagina ja limpos; sem titulo, descricao e imagem, `has_preview_data` falso."""

    reader = _HeadReader()
    try:
        reader.feed(decode_page(body, header_charset))
        reader.close()
    except _StopReading:
        pass

    title = clean_title(_first(reader.meta, _TITLE_KEYS))
    if title is None and reader.title_parts:
        title = clean_title("".join(reader.title_parts))
    site_name = clean_site_name(reader.meta.get(_SITE_NAME_KEY)) or clean_site_name(
        _host_of(final_url)
    )
    return PageMetadata(
        title=title,
        description=clean_description(_first(reader.meta, _DESCRIPTION_KEYS)),
        site_name=site_name,
        image_url=_image_url(_first(reader.meta, _IMAGE_KEYS), final_url),
    )
