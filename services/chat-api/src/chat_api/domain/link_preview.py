"""Regras puras da previa de link (SPEC-032, T051; ADR-051; pesquisa R5, R7, R9 e R13).

Sem banco, sem HTTP e sem dependencia:

- o resultado do pedido, `ready` ou `unavailable`, e a categoria da falha, que vai so
  para o log (N5);
- a validade (`CHAT_LINK_PREVIEW_TTL_SECONDS`) e o limite de pedidos por minuto (N6);
- as conferencias da ligacao ao envio, as mesmas do `UPDATE` condicional do modelo de
  dados (R9);
- a limpeza dos textos da pagina: `link_previews.title` ate 200 caracteres,
  `link_previews.description` ate 300 e `link_previews.site_name` ate 100 (R7).
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from chat_api.domain.outbound_address import BlockReason

__all__ = [
    "DESCRIPTION_MAX_LENGTH",
    "RATE_LIMIT_WINDOW",
    "SITE_NAME_MAX_LENGTH",
    "TITLE_MAX_LENGTH",
    "URL_MAX_LENGTH",
    "AttachedLinkPreview",
    "FetchFailureCategory",
    "FetchedPage",
    "ImageRejectedError",
    "LinkFetchError",
    "LinkPreview",
    "LinkPreviewStatus",
    "PageMetadata",
    "can_attach",
    "clean_description",
    "clean_site_name",
    "clean_text",
    "clean_title",
    "expires_at_for",
    "is_rate_limited",
    "rate_limit_window_start",
]

TITLE_MAX_LENGTH = 200
DESCRIPTION_MAX_LENGTH = 300
SITE_NAME_MAX_LENGTH = 100
URL_MAX_LENGTH = 2048
RATE_LIMIT_WINDOW = timedelta(minutes=1)

# Caracteres de direcao do texto (categoria `Cf`) que reordenam o que aparece na tela.
# Os demais `Cf`, como o que une os emoji compostos, ficam.
_DIRECTION_CHARACTERS = frozenset(
    "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
)


class LinkPreviewStatus(StrEnum):
    READY = "ready"
    UNAVAILABLE = "unavailable"


class FetchFailureCategory(StrEnum):
    """Por que a previa ficou indisponivel; so para o log (pesquisa, R13)."""

    BLOCKED = "blocked"
    TIMEOUT = "timeout"
    TOO_LARGE = "tooLarge"
    NOT_HTML = "notHtml"
    HTTP_ERROR = "httpError"
    NO_DATA = "noData"
    RATE_LIMITED = "rateLimited"
    DISABLED = "disabled"


class LinkFetchError(Exception):
    """A busca da pagina ou da imagem falhou. Nao leva o endereco (pesquisa, R13)."""

    def __init__(
        self,
        category: FetchFailureCategory,
        *,
        block_reason: BlockReason | None = None,
        redirects: int = 0,
    ) -> None:
        super().__init__(category.value)
        self.category = category
        self.block_reason = block_reason
        self.redirects = redirects


class ImageRejectedError(Exception):
    """A imagem da origem nao e JPEG, PNG, GIF nem WebP valida, ou e grande demais."""


@dataclass(frozen=True, slots=True)
class PageMetadata:
    """Dados da pagina ja limpos. `image_url` e absoluto, `http` ou `https`."""

    title: str | None = None
    description: str | None = None
    site_name: str | None = None
    image_url: str | None = None

    @property
    def has_preview_data(self) -> bool:
        """Previa pronta so com titulo, descricao ou imagem (pesquisa, R7)."""

        return bool(self.title or self.description or self.image_url)


@dataclass(frozen=True, slots=True)
class FetchedPage:
    """Pagina lida: os dados e quantos redirecionamentos a busca seguiu (para o log)."""

    metadata: PageMetadata
    redirects: int = 0


@dataclass(frozen=True, slots=True)
class LinkPreview:
    """Uma linha de `link_previews`."""

    id: str
    requested_by_user_id: str
    url: str
    status: LinkPreviewStatus
    created_at: datetime
    expires_at: datetime
    title: str | None = None
    description: str | None = None
    site_name: str | None = None
    image_source_url: str | None = None
    message_id: str | None = None

    def __post_init__(self) -> None:
        if self.status is LinkPreviewStatus.READY:
            if not (self.title or self.description or self.image_source_url):
                raise ValueError("A previa pronta precisa de titulo, descricao ou imagem.")
        elif any(
            value is not None
            for value in (
                self.title,
                self.description,
                self.site_name,
                self.image_source_url,
                self.message_id,
            )
        ):
            raise ValueError("A previa indisponivel nao guarda dados nem entra em mensagem.")

    @classmethod
    def ready(
        cls,
        *,
        id: str,
        requested_by_user_id: str,
        url: str,
        metadata: PageMetadata,
        created_at: datetime,
        ttl_seconds: int,
    ) -> LinkPreview:
        return cls(
            id=id,
            requested_by_user_id=requested_by_user_id,
            url=url,
            status=LinkPreviewStatus.READY,
            created_at=created_at,
            expires_at=expires_at_for(created_at, ttl_seconds),
            title=metadata.title,
            description=metadata.description,
            site_name=metadata.site_name,
            image_source_url=metadata.image_url,
        )

    @classmethod
    def unavailable(
        cls,
        *,
        id: str,
        requested_by_user_id: str,
        url: str,
        created_at: datetime,
        ttl_seconds: int,
    ) -> LinkPreview:
        return cls(
            id=id,
            requested_by_user_id=requested_by_user_id,
            url=url,
            status=LinkPreviewStatus.UNAVAILABLE,
            created_at=created_at,
            expires_at=expires_at_for(created_at, ttl_seconds),
        )

    @property
    def has_image(self) -> bool:
        return self.image_source_url is not None

    def attached_view(self) -> AttachedLinkPreview:
        """O que a mensagem mostra (`Message.linkPreview`); nunca o endereco da imagem."""

        return AttachedLinkPreview(
            id=self.id,
            url=self.url,
            title=self.title,
            description=self.description,
            site_name=self.site_name,
            has_image=self.has_image,
        )


@dataclass(frozen=True, slots=True)
class AttachedLinkPreview:
    """`Message.linkPreview` (modelo de dados): `id`, `url`, textos e `hasImage`."""

    id: str
    url: str
    title: str | None
    description: str | None
    site_name: str | None
    has_image: bool


def expires_at_for(created_at: datetime, ttl_seconds: int) -> datetime:
    """Validade da previa pendente: `created_at` mais `CHAT_LINK_PREVIEW_TTL_SECONDS`."""

    if ttl_seconds <= 0:
        raise ValueError("A validade da previa deve ser positiva.")
    return created_at + timedelta(seconds=ttl_seconds)


def rate_limit_window_start(now: datetime) -> datetime:
    """Inicio da janela do limite de pedidos: o ultimo minuto."""

    return now - RATE_LIMIT_WINDOW


def is_rate_limited(requests_in_window: int, max_per_minute: int) -> bool:
    """Acima do limite quando os pedidos do ultimo minuto, inclusive os indisponiveis e
    sem contar o atual, ja chegaram a `CHAT_LINK_PREVIEW_MAX_PER_MINUTE` (N6)."""

    return requests_in_window >= max_per_minute


def can_attach(
    preview: LinkPreview,
    *,
    author_user_id: str,
    message_first_link: str | None,
    now: datetime,
) -> bool:
    """A previa entra no envio so se (pesquisa, R9):

    - foi pedida por quem envia;
    - esta `ready`, nao venceu e nao foi usada em outra mensagem;
    - e do primeiro link do texto enviado (`first_link(body)` igual ao `url`).

    E a mesma regra do `UPDATE` condicional do modelo de dados; o repositorio a aplica
    no banco, na transacao da mensagem.
    """

    return (
        preview.requested_by_user_id == author_user_id
        and preview.status is LinkPreviewStatus.READY
        and preview.message_id is None
        and preview.expires_at > now
        and message_first_link is not None
        and preview.url == message_first_link
    )


def clean_text(value: str | None, max_length: int) -> str | None:
    """Texto simples para a previa: sem controles nem caracteres de direcao, espacos
    juntados e cortado em `max_length` pontos de codigo. Vazio vira `None`.

    As entidades HTML ja chegam decodificadas pela leitura da pagina.
    """

    if value is None:
        return None
    kept: list[str] = []
    for char in value:
        if char in _DIRECTION_CHARACTERS:
            continue
        category = unicodedata.category(char)
        if category == "Cc" or category in ("Zl", "Zp"):
            # Quebras e tabulacoes viram espaco; os demais controles saem.
            kept.append(" " if char.isspace() else "")
            continue
        kept.append(char)
    collapsed = " ".join("".join(kept).split())
    if not collapsed:
        return None
    return collapsed[:max_length].rstrip() or None


def clean_title(value: str | None) -> str | None:
    return clean_text(value, TITLE_MAX_LENGTH)


def clean_description(value: str | None) -> str | None:
    return clean_text(value, DESCRIPTION_MAX_LENGTH)


def clean_site_name(value: str | None) -> str | None:
    return clean_text(value, SITE_NAME_MAX_LENGTH)
