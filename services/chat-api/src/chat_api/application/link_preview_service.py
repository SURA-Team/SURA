"""Caso de uso da previa de link: `createLinkPreview` e `getLinkPreviewImage`.

SPEC-032, T057; ADR-051; pesquisa R5, R6, R8 e R13.

`create_link_preview`, nesta ordem:

1. `url` com esquema `http` ou `https`, com servidor e ate 2.048 caracteres; fora disso,
   HTTP 400 `VALIDATION_ERROR` em `url` (ADR-011);
2. colaborador ativo no Chat, como no ticket da SPEC-024; senao, HTTP 409;
3. previa desligada (`CHAT_LINK_PREVIEW_ENABLED`): `unavailable`, sem buscar (N11);
4. limite de pedidos por minuto, contado no banco com a trava do colaborador: acima
   dele, `unavailable`, sem buscar e sem gravar (N6); abaixo, a linha do pedido e
   gravada como `unavailable` na mesma transacao, antes da busca, para que pedidos
   simultaneos ja a contem;
5. conferencia do destino sem rede (esquema, porta, servidores do SURA, endereco
   literal): bloqueado, `unavailable` sem chamar a busca;
6. busca da pagina com as protecoes de R6 (a conferencia de cada endereco resolvido
   acontece na abertura da conexao, na infraestrutura) e leitura dos dados (R7);
7. a linha do pedido passa a `ready` quando ha previa; senao, fica `unavailable`.

A resposta nunca diz o motivo da indisponibilidade (N5). O log `chat_link_preview_fetch`
leva o resultado, a categoria, a duracao e os redirecionamentos, nunca o endereco, o
titulo nem a descricao (R13). A busca acontece fora de qualquer transacao.

`get_link_preview_image`: previa desligada, inexistente, sem imagem, que o colaborador nao
ve, origem que nao responde ou imagem recusada levantam `LinkPreviewNotFoundError`, a
mesma resposta para todos (HTTP 404 `LINK_PREVIEW_NOT_FOUND`, ADR-019). A conferencia de
quem ve vem antes do cache da instancia. Fora do cache, a busca na origem conta no limite
de imagens por colaborador por minuto (`CHAT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE`, decisao
da Tech Lead de 2026-12-14), pelo mesmo mecanismo do limite de pedidos: acima dele, o
mesmo 404, sem buscar; abaixo, a busca e gravada antes de acontecer.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import NoReturn, Protocol
from urllib.parse import urlsplit

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    InvalidFieldError,
)
from chat_api.application.member_sync_service import utc_now
from chat_api.application.ports.link_preview import (
    ImageFetcher,
    ImageRecoder,
    LinkPreviewImageCache,
    PageFetcher,
)
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.domain.link_preview import (
    URL_MAX_LENGTH,
    AttachedLinkPreview,
    FetchFailureCategory,
    ImageRejectedError,
    LinkFetchError,
    LinkPreview,
    LinkPreviewStatus,
    is_rate_limited,
    rate_limit_window_start,
)
from chat_api.domain.member import MemberStatus
from chat_api.domain.outbound_address import (
    ALLOWED_SCHEMES,
    BlockedDestinationError,
    BlockReason,
    OutboundPolicy,
)
from chat_api.domain.permissions import Principal
from chat_api.settings import LinkPreviewSettings

URL_FIELD = "url"
MonotonicClock = Callable[[], float]


class LinkPreviewNotFoundError(Exception):
    """Sem imagem para quem pediu, qualquer que seja o motivo (HTTP 404, ADR-019)."""


@dataclass(frozen=True, slots=True)
class LinkPreviewResultView:
    """`LinkPreviewResult` do contrato."""

    status: LinkPreviewStatus
    url: str
    preview: AttachedLinkPreview | None = None
    expires_at: datetime | None = None


class LinkPreviewLogPort(Protocol):
    """Log tecnico da previa. Nunca recebe o endereco, o titulo nem a descricao (R13)."""

    def fetch(
        self,
        *,
        result: LinkPreviewStatus,
        category: FetchFailureCategory | None,
        block_reason: BlockReason | None,
        duration_ms: int,
        redirects: int,
        correlation_id: str | None,
    ) -> None: ...

    def image(
        self,
        *,
        served: bool,
        category: str | None,
        from_cache: bool,
        duration_ms: int,
        correlation_id: str | None,
    ) -> None: ...


class LinkPreviewService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        settings: LinkPreviewSettings,
        policy: OutboundPolicy,
        page_fetcher: PageFetcher,
        image_fetcher: ImageFetcher,
        image_recoder: ImageRecoder,
        image_cache: LinkPreviewImageCache,
        log: LinkPreviewLogPort,
        *,
        clock: Callable[[], datetime] = utc_now,
        monotonic: MonotonicClock = time.monotonic,
        new_id: Callable[[], str] = lambda: str(uuid.uuid4()),
    ) -> None:
        self._unit_of_work = unit_of_work
        self._settings = settings
        self._policy = policy
        self._page_fetcher = page_fetcher
        self._image_fetcher = image_fetcher
        self._image_recoder = image_recoder
        self._image_cache = image_cache
        self._log = log
        self._clock = clock
        self._monotonic = monotonic
        self._new_id = new_id

    def create_link_preview(
        self, principal: Principal, url: str, *, correlation_id: str | None
    ) -> LinkPreviewResultView:
        user_id = _user_id(principal)
        validate_preview_url(url)
        started = self._monotonic()
        now = self._clock()

        with self._unit_of_work() as repos:
            member = repos.members.get(user_id)
            # O que `chat_members` diz; sem registro, nao ha inativacao conhecida.
            if member is not None and member.status is not MemberStatus.ACTIVE:
                raise ConversationActionNotAllowedError
            if not self._settings.enabled:
                return self._unavailable_without_row(
                    url, FetchFailureCategory.DISABLED, started, correlation_id
                )
            # Contar e reservar sob a mesma trava: sem ela, pedidos simultaneos liam a
            # mesma contagem durante a busca e passavam todos do limite (N6).
            repos.link_previews.lock_requester(user_id)
            recent = repos.link_previews.count_requested_since(
                user_id, rate_limit_window_start(now)
            )
            limited = is_rate_limited(recent, self._settings.max_per_minute)
            if not limited:
                reservation = LinkPreview.unavailable(
                    id=self._new_id(),
                    requested_by_user_id=user_id,
                    url=url,
                    created_at=now,
                    ttl_seconds=self._settings.ttl_seconds,
                )
                repos.link_previews.add(reservation)
        if limited:
            return self._unavailable_without_row(
                url, FetchFailureCategory.RATE_LIMITED, started, correlation_id
            )

        redirects = 0
        try:
            self._policy.check_url(url)
            page = self._page_fetcher.fetch_page(url)
            redirects = page.redirects
            if not page.metadata.has_preview_data:
                raise LinkFetchError(FetchFailureCategory.NO_DATA, redirects=redirects)
        except BlockedDestinationError as exc:
            return self._unavailable(
                url,
                FetchFailureCategory.BLOCKED,
                exc.reason,
                0,
                started,
                correlation_id,
            )
        except LinkFetchError as exc:
            return self._unavailable(
                url,
                exc.category,
                exc.block_reason,
                exc.redirects,
                started,
                correlation_id,
            )

        preview = LinkPreview.ready(
            id=reservation.id,
            requested_by_user_id=user_id,
            url=url,
            metadata=page.metadata,
            created_at=now,
            ttl_seconds=self._settings.ttl_seconds,
        )
        with self._unit_of_work() as repos:
            repos.link_previews.mark_ready(preview)
        self._log.fetch(
            result=LinkPreviewStatus.READY,
            category=None,
            block_reason=None,
            duration_ms=self._elapsed_ms(started),
            redirects=redirects,
            correlation_id=correlation_id,
        )
        return LinkPreviewResultView(
            status=LinkPreviewStatus.READY,
            url=url,
            preview=preview.attached_view(),
            expires_at=preview.expires_at,
        )

    def get_link_preview_image(
        self, principal: Principal, link_preview_id: str, *, correlation_id: str | None
    ) -> bytes:
        user_id = _user_id(principal)
        started = self._monotonic()
        now = self._clock()
        if not self._settings.enabled:
            self._image_refused(FetchFailureCategory.DISABLED.value, started, correlation_id)
        with self._unit_of_work() as repos:
            source = repos.link_previews.image_source_for(link_preview_id, user_id, now)
        if source is None:
            self._image_refused("notVisible", started, correlation_id)

        cached = self._image_cache.get(source.link_preview_id)
        if cached is not None:
            self._log.image(
                served=True,
                category=None,
                from_cache=True,
                duration_ms=self._elapsed_ms(started),
                correlation_id=correlation_id,
            )
            return cached

        # Contar e gravar sob a trava do colaborador, como no limite de pedidos (N6), para
        # valer entre instancias.
        with self._unit_of_work() as repos:
            repos.link_previews.lock_requester(user_id)
            recent = repos.link_previews.count_image_fetches_since(
                user_id, rate_limit_window_start(now)
            )
            limited = is_rate_limited(recent, self._settings.image_max_per_minute)
            if not limited:
                repos.link_previews.add_image_fetch(
                    id=self._new_id(), user_id=user_id, fetched_at=now
                )
        if limited:
            self._image_refused(
                FetchFailureCategory.RATE_LIMITED.value, started, correlation_id
            )

        try:
            self._policy.check_url(source.image_source_url)
            image = self._image_recoder.recode(
                self._image_fetcher.fetch_image(source.image_source_url)
            )
        except BlockedDestinationError:
            self._image_refused(FetchFailureCategory.BLOCKED.value, started, correlation_id)
        except LinkFetchError as exc:
            self._image_refused(exc.category.value, started, correlation_id)
        except ImageRejectedError:
            self._image_refused("imageRejected", started, correlation_id)

        self._image_cache.put(source.link_preview_id, image)
        self._log.image(
            served=True,
            category=None,
            from_cache=False,
            duration_ms=self._elapsed_ms(started),
            correlation_id=correlation_id,
        )
        return image

    def _unavailable(
        self,
        url: str,
        category: FetchFailureCategory,
        block_reason: BlockReason | None,
        redirects: int,
        started: float,
        correlation_id: str | None,
    ) -> LinkPreviewResultView:
        # A linha do pedido ja foi gravada `unavailable` antes da busca: conta no limite
        # de pedidos e sai pela limpeza (N6, N13).
        self._log.fetch(
            result=LinkPreviewStatus.UNAVAILABLE,
            category=category,
            block_reason=block_reason,
            duration_ms=self._elapsed_ms(started),
            redirects=redirects,
            correlation_id=correlation_id,
        )
        return LinkPreviewResultView(status=LinkPreviewStatus.UNAVAILABLE, url=url)

    def _unavailable_without_row(
        self,
        url: str,
        category: FetchFailureCategory,
        started: float,
        correlation_id: str | None,
    ) -> LinkPreviewResultView:
        self._log.fetch(
            result=LinkPreviewStatus.UNAVAILABLE,
            category=category,
            block_reason=None,
            duration_ms=self._elapsed_ms(started),
            redirects=0,
            correlation_id=correlation_id,
        )
        return LinkPreviewResultView(status=LinkPreviewStatus.UNAVAILABLE, url=url)

    def _image_refused(
        self, category: str, started: float, correlation_id: str | None
    ) -> NoReturn:
        self._log.image(
            served=False,
            category=category,
            from_cache=False,
            duration_ms=self._elapsed_ms(started),
            correlation_id=correlation_id,
        )
        raise LinkPreviewNotFoundError

    def _elapsed_ms(self, started: float) -> int:
        return max(0, round((self._monotonic() - started) * 1000))


def validate_preview_url(url: str) -> None:
    """Esquema `http` ou `https`, servidor e ate 2.048 caracteres (contrato, ADR-011).

    O endereco com esquema valido mas bloqueado (porta, endereco interno, SURA) nao e 400:
    vira `unavailable` (pesquisa, R5).
    """

    if not url or len(url) > URL_MAX_LENGTH:
        raise InvalidFieldError(URL_FIELD)
    try:
        parts = urlsplit(url)
        hostname = parts.hostname
    except ValueError as exc:
        raise InvalidFieldError(URL_FIELD) from exc
    if parts.scheme.lower() not in ALLOWED_SCHEMES or not hostname:
        raise InvalidFieldError(URL_FIELD)


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id
