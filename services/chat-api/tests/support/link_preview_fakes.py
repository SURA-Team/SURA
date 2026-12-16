"""Dubles da previa de link (SPEC-032): busca, imagem, log e repositorio em memoria.

Nenhum deles sai para a rede. `install_link_preview_fakes` troca, no app de teste, a busca
da pagina e da imagem pelos dubles e da um cache de imagens novo a cada teste.
"""

from __future__ import annotations

import io
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime
from types import SimpleNamespace
from typing import Any

from PIL import Image

from chat_api.application.ports.link_preview import LinkPreviewImageSource
from chat_api.domain.link_preview import (
    AttachedLinkPreview,
    FetchedPage,
    FetchFailureCategory,
    LinkFetchError,
    LinkPreview,
    LinkPreviewStatus,
    PageMetadata,
    can_attach,
)
from chat_api.domain.member import MemberState
from chat_api.domain.outbound_address import BlockReason
from chat_api.infrastructure.link_preview.image_memory_cache import ImageMemoryCache

PAGE_WITH_DATA = PageMetadata(
    title="Escala da semana",
    description="Plantões de 8 a 14 de dezembro.",
    site_name="Exemplo",
    image_url="https://exemplo.com.br/capa.png",
)


def png_bytes(size: tuple[int, int] = (40, 20), color: tuple[int, int, int] = (200, 30, 30)) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", size, color).save(output, format="PNG")
    return output.getvalue()


@dataclass
class FakePageFetcher:
    """`PageFetcher` por endereco; o que nao esta no mapa e erro HTTP."""

    pages: dict[str, PageMetadata | LinkFetchError] = field(default_factory=dict)
    calls: list[str] = field(default_factory=list)

    def fetch_page(self, url: str) -> FetchedPage:
        self.calls.append(url)
        result = self.pages.get(url, LinkFetchError(FetchFailureCategory.HTTP_ERROR))
        if isinstance(result, LinkFetchError):
            raise result
        return FetchedPage(metadata=result, redirects=0)


@dataclass
class FakeImageFetcher:
    images: dict[str, bytes | LinkFetchError] = field(default_factory=dict)
    calls: list[str] = field(default_factory=list)

    def fetch_image(self, url: str) -> bytes:
        self.calls.append(url)
        result = self.images.get(url, LinkFetchError(FetchFailureCategory.HTTP_ERROR))
        if isinstance(result, LinkFetchError):
            raise result
        return result


@dataclass
class RecordingLinkPreviewLog:
    fetches: list[dict[str, Any]] = field(default_factory=list)
    images: list[dict[str, Any]] = field(default_factory=list)

    def fetch(
        self,
        *,
        result: LinkPreviewStatus,
        category: FetchFailureCategory | None,
        block_reason: BlockReason | None,
        duration_ms: int,
        redirects: int,
        correlation_id: str | None,
    ) -> None:
        self.fetches.append(
            {
                "result": result,
                "category": category,
                "block_reason": block_reason,
                "duration_ms": duration_ms,
                "redirects": redirects,
                "correlation_id": correlation_id,
            }
        )

    def image(
        self,
        *,
        served: bool,
        category: str | None,
        from_cache: bool,
        duration_ms: int,
        correlation_id: str | None,
    ) -> None:
        self.images.append(
            {
                "served": served,
                "category": category,
                "from_cache": from_cache,
                "duration_ms": duration_ms,
                "correlation_id": correlation_id,
            }
        )


@dataclass
class InMemoryLinkPreviewRepository:
    """`LinkPreviewRepository` em memoria; `visible_to` diz quem ve a previa ligada."""

    rows: dict[str, LinkPreview] = field(default_factory=dict)
    visible_to: dict[str, set[str]] = field(default_factory=dict)
    locked_requesters: list[str] = field(default_factory=list)
    image_fetches: list[tuple[str, datetime]] = field(default_factory=list)

    def add(self, preview: LinkPreview) -> None:
        self.rows[preview.id] = preview

    def lock_requester(self, user_id: str) -> None:
        self.locked_requesters.append(user_id)

    def add_image_fetch(self, *, id: str, user_id: str, fetched_at: datetime) -> None:
        self.image_fetches.append((user_id, fetched_at))

    def count_image_fetches_since(self, user_id: str, since: datetime) -> int:
        return sum(1 for who, at in self.image_fetches if who == user_id and at >= since)

    def mark_ready(self, preview: LinkPreview) -> None:
        row = self.rows.get(preview.id)
        if row is not None and row.message_id is None:
            self.rows[preview.id] = preview

    def count_requested_since(self, user_id: str, since: datetime) -> int:
        return sum(
            1
            for row in self.rows.values()
            if row.requested_by_user_id == user_id and row.created_at >= since
        )

    def attach_to_message(
        self,
        *,
        link_preview_id: str,
        message_id: str,
        author_user_id: str,
        message_first_link: str | None,
        now: datetime,
    ) -> AttachedLinkPreview | None:
        row = self.rows.get(link_preview_id)
        if row is None or not can_attach(
            row, author_user_id=author_user_id, message_first_link=message_first_link, now=now
        ):
            return None
        self.rows[row.id] = replace(row, message_id=message_id)
        return row.attached_view()

    def detach_from_message(self, message_id: str, *, now: datetime) -> None:
        for row in list(self.rows.values()):
            if row.message_id == message_id:
                self.rows[row.id] = replace(row, message_id=None, expires_at=now)

    def for_messages(self, message_ids: Sequence[str]) -> dict[str, AttachedLinkPreview]:
        wanted = set(message_ids)
        return {
            row.message_id: row.attached_view()
            for row in self.rows.values()
            if row.message_id is not None and row.message_id in wanted
        }

    def image_source_for(
        self, link_preview_id: str, user_id: str, now: datetime
    ) -> LinkPreviewImageSource | None:
        row = self.rows.get(link_preview_id)
        if row is None or row.image_source_url is None:
            return None
        if row.message_id is None:
            allowed = row.requested_by_user_id == user_id and row.expires_at > now
        else:
            allowed = user_id in self.visible_to.get(row.message_id, set())
        if not allowed:
            return None
        return LinkPreviewImageSource(row.id, row.image_source_url)

    def delete_expired_unattached(self, now: datetime) -> int:
        expired = [
            key
            for key, row in self.rows.items()
            if row.message_id is None and row.expires_at < now
        ]
        for key in expired:
            del self.rows[key]
        return len(expired)

    def delete_image_fetches_before(self, before: datetime) -> int:
        kept = [fetch for fetch in self.image_fetches if fetch[1] >= before]
        deleted = len(self.image_fetches) - len(kept)
        self.image_fetches = kept
        return deleted


@dataclass
class InMemoryMembers:
    states: dict[str, MemberState] = field(default_factory=dict)

    def get(self, user_id: str) -> MemberState | None:
        return self.states.get(user_id)


@dataclass
class InMemoryUnitOfWork:
    """Unidade de trabalho so com `members` e `link_previews`, o que a previa usa."""

    link_previews: InMemoryLinkPreviewRepository = field(
        default_factory=InMemoryLinkPreviewRepository
    )
    members: InMemoryMembers = field(default_factory=InMemoryMembers)
    opened: int = 0

    @contextmanager
    def __call__(self) -> Iterator[Any]:
        self.opened += 1
        yield SimpleNamespace(members=self.members, link_previews=self.link_previews)


@dataclass
class LinkPreviewFakes:
    pages: FakePageFetcher
    images: FakeImageFetcher
    cache: ImageMemoryCache


def install_link_preview_fakes(app: Any) -> LinkPreviewFakes:
    """Troca a busca por dubles no app FastAPI de teste (sem rede)."""

    from chat_api.api.link_preview_dependencies import (
        get_link_preview_image_cache,
        get_link_preview_image_fetcher,
        get_link_preview_page_fetcher,
    )

    fakes = LinkPreviewFakes(FakePageFetcher(), FakeImageFetcher(), ImageMemoryCache())
    app.dependency_overrides[get_link_preview_page_fetcher] = lambda: fakes.pages
    app.dependency_overrides[get_link_preview_image_fetcher] = lambda: fakes.images
    app.dependency_overrides[get_link_preview_image_cache] = lambda: fakes.cache
    return fakes
