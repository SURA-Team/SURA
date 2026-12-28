"""Busca segura da pagina e da imagem da previa (SPEC-032, T053; ADR-051; pesquisa R6).

O cliente HTTP da busca e proprio, separado do cliente das chamadas internas (FR-007):

- sem cookies: nenhum e guardado nem enviado, nem entre os redirecionamentos;
- sem `Authorization`, sem `Referer`, sem o identificador de correlacao e sem *proxy*
  das variaveis de ambiente (`trust_env=False`);
- `User-Agent` fixo e generico e `Accept-Language: pt-BR`;
- `Accept-Encoding: identity`, e a resposta comprimida e recusada: o limite de bytes vale
  para o que chega da rede, sem descompressao que o ultrapasse (bomba de gzip/brotli);
- redirecionamentos seguidos a mao, ate `CHAT_LINK_PREVIEW_MAX_REDIRECTS`, com todas as
  conferencias de novo a cada salto;
- tempo total (resolucao, conexao, redirecionamentos e leitura) e tamanho maximo.

A conferencia do endereco resolvido acontece na abertura da conexao, no
`SafeNetworkBackend`. Cada busca usa um cliente novo, sem conexao reaproveitada.

Qualquer falha sai como `LinkFetchError`, com a categoria so para o log e sem o endereco.
"""

from __future__ import annotations

import functools
import http.cookiejar
import ssl
import time
from collections.abc import Callable
from dataclasses import dataclass

import certifi
import httpcore
import httpx

from chat_api.domain.link_preview import (
    FetchedPage,
    FetchFailureCategory,
    LinkFetchError,
)
from chat_api.domain.outbound_address import (
    BlockedDestinationError,
    BlockReason,
    OutboundPolicy,
)
from chat_api.infrastructure.link_preview.page_metadata_parser import (
    parse_page_metadata,
)
from chat_api.infrastructure.link_preview.safe_network_backend import (
    Clock,
    Resolver,
    SafeNetworkBackend,
)
from chat_api.settings import ChatSettings, LinkPreviewSettings

USER_AGENT = "SURA-Previa-de-Link/1.0"
ACCEPT_LANGUAGE = "pt-BR"
PAGE_ACCEPT = "text/html,application/xhtml+xml;q=0.9"
IMAGE_ACCEPT = "image/jpeg,image/png,image/gif,image/webp;q=0.9"
HTML_MEDIA_TYPES = frozenset({"text/html", "application/xhtml+xml"})
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
_IDENTITY_ENCODINGS = frozenset({"", "identity"})

TransportFactory = Callable[[float], httpx.BaseTransport]


def outbound_policy_from_settings(settings: ChatSettings) -> OutboundPolicy:
    """Dominios bloqueados mais os servidores das URLs-base da configuracao (R6)."""

    return OutboundPolicy.build(
        blocked_hosts=settings.link_preview.blocked_hosts,
        internal_base_urls=(
            settings.auth_api.base_url,
            settings.users_api.base_url,
            settings.org_api.base_url,
            settings.files_api.base_url,
            settings.realtime_public_url,
        ),
        test_allowed_hosts=settings.link_preview.test_allowed_hosts,
    )


class _RejectAllCookies(http.cookiejar.DefaultCookiePolicy):
    """Nenhum cookie e guardado nem devolvido (FR-007)."""

    def set_ok(self, cookie: http.cookiejar.Cookie, request: object) -> bool:
        return False

    def return_ok(self, cookie: http.cookiejar.Cookie, request: object) -> bool:
        return False


@functools.cache
def default_ssl_context() -> ssl.SSLContext:
    """Contexto TLS com a verificacao de certificado, montado uma vez por processo.

    Ler a lista de autoridades a cada busca custaria parte do prazo da pagina.
    """

    return ssl.create_default_context(cafile=certifi.where())


class SafeHTTPTransport(httpx.HTTPTransport):
    """Transporte do `httpx` sobre o `SafeNetworkBackend`, sem *proxy* e sem retentativa.

    O `httpx` 0.x nao recebe o *backend* de rede no construtor: o conjunto de conexoes do
    `httpcore` e trocado por um com o *backend* seguro, o mesmo que o `HTTPTransport`
    montaria sem *proxy*.
    """

    def __init__(
        self,
        backend: httpcore.NetworkBackend,
        ssl_context: ssl.SSLContext | None = None,
    ) -> None:
        context = ssl_context or default_ssl_context()
        super().__init__(verify=context, trust_env=False, retries=0)
        self._pool.close()
        self._pool = httpcore.ConnectionPool(
            ssl_context=context,
            max_connections=1,
            max_keepalive_connections=0,
            http1=True,
            http2=False,
            retries=0,
            network_backend=backend,
        )


@dataclass(frozen=True, slots=True)
class FetchedResource:
    """Resposta lida: o endereco final, o tipo, a codificacao e ate `max_bytes` bytes."""

    final_url: str
    media_type: str
    charset: str | None
    body: bytes
    redirects: int
    truncated: bool


class SafeFetcher:
    """Busca um endereco externo com as protecoes do ADR-051."""

    def __init__(
        self,
        policy: OutboundPolicy,
        *,
        resolver: Resolver | None = None,
        transport_factory: TransportFactory | None = None,
        clock: Clock = time.monotonic,
    ) -> None:
        self._policy = policy
        self._clock = clock
        self._transport_factory = transport_factory or (
            lambda deadline: SafeHTTPTransport(
                SafeNetworkBackend(policy, deadline=deadline, resolver=resolver, clock=clock)
            )
        )

    def fetch(
        self,
        url: str,
        *,
        timeout_seconds: float,
        max_bytes: int,
        max_redirects: int,
        accept: str,
        html_only: bool,
        truncate: bool,
    ) -> FetchedResource:
        """Busca `url`.

        - `html_only`: tipo diferente de HTML vira `notHtml`;
        - `truncate`: a leitura para em `max_bytes` e devolve o comeco (pagina); sem ele,
          passar de `max_bytes` vira `tooLarge` (imagem).
        """

        deadline = self._clock() + timeout_seconds
        redirects = 0
        try:
            with httpx.Client(
                transport=self._transport_factory(deadline),
                trust_env=False,
                follow_redirects=False,
                cookies=http.cookiejar.CookieJar(policy=_RejectAllCookies()),
                timeout=httpx.Timeout(timeout_seconds),
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": accept,
                    "Accept-Language": ACCEPT_LANGUAGE,
                    "Accept-Encoding": "identity",
                },
            ) as client:
                current = httpx.URL(url)
                while True:
                    self._check(current, redirects)
                    if self._clock() >= deadline:
                        raise LinkFetchError(FetchFailureCategory.TIMEOUT, redirects=redirects)
                    request = client.build_request("GET", current)
                    response = client.send(request, stream=True)
                    try:
                        location = response.headers.get("Location")
                        if response.status_code in _REDIRECT_STATUSES and location:
                            if redirects >= max_redirects:
                                raise LinkFetchError(
                                    FetchFailureCategory.HTTP_ERROR, redirects=redirects
                                )
                            current = response.url.join(location).copy_with(fragment=None)
                            redirects += 1
                            continue
                        return self._read(
                            response,
                            redirects=redirects,
                            deadline=deadline,
                            max_bytes=max_bytes,
                            html_only=html_only,
                            truncate=truncate,
                        )
                    finally:
                        response.close()
        except LinkFetchError:
            raise
        except BlockedDestinationError as exc:
            raise LinkFetchError(
                FetchFailureCategory.BLOCKED, block_reason=exc.reason, redirects=redirects
            ) from None
        except httpx.TimeoutException:
            raise LinkFetchError(FetchFailureCategory.TIMEOUT, redirects=redirects) from None
        except httpx.InvalidURL:
            raise LinkFetchError(
                FetchFailureCategory.BLOCKED, block_reason=BlockReason.SCHEME, redirects=redirects
            ) from None
        except (httpx.HTTPError, httpx.StreamError, httpx.CookieConflict, ValueError):
            raise LinkFetchError(FetchFailureCategory.HTTP_ERROR, redirects=redirects) from None

    def _check(self, url: httpx.URL, redirects: int) -> None:
        try:
            self._policy.check_destination(
                url.scheme, url.raw_host.decode("ascii", "replace"), url.port
            )
        except BlockedDestinationError as exc:
            raise LinkFetchError(
                FetchFailureCategory.BLOCKED, block_reason=exc.reason, redirects=redirects
            ) from None

    def _read(
        self,
        response: httpx.Response,
        *,
        redirects: int,
        deadline: float,
        max_bytes: int,
        html_only: bool,
        truncate: bool,
    ) -> FetchedResource:
        if not response.is_success:
            raise LinkFetchError(FetchFailureCategory.HTTP_ERROR, redirects=redirects)
        media_type, charset = _content_type(response.headers.get("Content-Type"))
        if html_only and media_type not in HTML_MEDIA_TYPES:
            raise LinkFetchError(FetchFailureCategory.NOT_HTML, redirects=redirects)
        encoding = response.headers.get("Content-Encoding", "").strip().lower()
        if encoding not in _IDENTITY_ENCODINGS:
            raise LinkFetchError(FetchFailureCategory.HTTP_ERROR, redirects=redirects)
        declared = _declared_length(response.headers.get("Content-Length"))
        if not truncate and declared is not None and declared > max_bytes:
            raise LinkFetchError(FetchFailureCategory.TOO_LARGE, redirects=redirects)

        body = bytearray()
        truncated = False
        # Sem `Content-Encoding` (conferido acima), o `httpx` nao descomprime nada.
        for chunk in response.iter_bytes():
            if self._clock() >= deadline:
                raise LinkFetchError(FetchFailureCategory.TIMEOUT, redirects=redirects)
            body.extend(chunk)
            if len(body) > max_bytes:
                if not truncate:
                    raise LinkFetchError(FetchFailureCategory.TOO_LARGE, redirects=redirects)
                del body[max_bytes:]
                truncated = True
                break
        return FetchedResource(
            final_url=str(response.url),
            media_type=media_type,
            charset=charset,
            body=bytes(body),
            redirects=redirects,
            truncated=truncated,
        )


def _content_type(value: str | None) -> tuple[str, str | None]:
    if not value:
        return "", None
    media_type, *params = value.split(";")
    charset = None
    for param in params:
        name, _, param_value = param.partition("=")
        if name.strip().lower() == "charset" and param_value.strip():
            charset = param_value.strip().strip("\"'")
    return media_type.strip().lower(), charset


def _declared_length(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value.strip())
    except ValueError:
        return None


class SafePageFetcher:
    """`PageFetcher`: busca a pagina e le os dados do `<head>` (pesquisa, R6 e R7)."""

    def __init__(self, fetcher: SafeFetcher, settings: LinkPreviewSettings) -> None:
        self._fetcher = fetcher
        self._settings = settings

    def fetch_page(self, url: str) -> FetchedPage:
        resource = self._fetcher.fetch(
            url,
            timeout_seconds=self._settings.page_timeout_seconds,
            max_bytes=self._settings.page_max_bytes,
            max_redirects=self._settings.max_redirects,
            accept=PAGE_ACCEPT,
            html_only=True,
            truncate=True,
        )
        metadata = parse_page_metadata(
            resource.body, final_url=resource.final_url, header_charset=resource.charset
        )
        return FetchedPage(metadata=metadata, redirects=resource.redirects)


class SafeImageFetcher:
    """`ImageFetcher`: busca a imagem na origem, com 3 s e 5 MB (pesquisa, R8)."""

    def __init__(self, fetcher: SafeFetcher, settings: LinkPreviewSettings) -> None:
        self._fetcher = fetcher
        self._settings = settings

    def fetch_image(self, url: str) -> bytes:
        resource = self._fetcher.fetch(
            url,
            timeout_seconds=self._settings.image_timeout_seconds,
            max_bytes=self._settings.image_max_bytes,
            max_redirects=self._settings.max_redirects,
            accept=IMAGE_ACCEPT,
            html_only=False,
            truncate=False,
        )
        return resource.body
