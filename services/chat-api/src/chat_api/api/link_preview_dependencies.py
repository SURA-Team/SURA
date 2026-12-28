"""Dependencias FastAPI da previa de link (SPEC-032, T060).

A busca usa um cliente HTTP proprio, separado do das chamadas internas (FR-007), montado
a cada pedido com a politica de saida da configuracao. O cache das imagens, a
recodificacao e o log sao um por processo, para o cache valer entre requisicoes (N9).
Os testes trocam a busca da pagina e da imagem por dubles, sem rede.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from chat_api.api.dependencies import get_chat_settings, get_unit_of_work
from chat_api.application.link_preview_service import (
    LinkPreviewLogPort,
    LinkPreviewService,
)
from chat_api.application.ports.link_preview import (
    ImageFetcher,
    ImageRecoder,
    LinkPreviewImageCache,
    PageFetcher,
)
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.infrastructure.link_preview.image_memory_cache import ImageMemoryCache
from chat_api.infrastructure.link_preview.link_preview_log import LinkPreviewLog
from chat_api.infrastructure.link_preview.pillow_image_recoder import PillowImageRecoder
from chat_api.infrastructure.link_preview.safe_fetcher import (
    SafeFetcher,
    SafeImageFetcher,
    SafePageFetcher,
    outbound_policy_from_settings,
)
from chat_api.settings import ChatSettings


def get_link_preview_page_fetcher(
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> PageFetcher:
    fetcher = SafeFetcher(outbound_policy_from_settings(settings))
    return SafePageFetcher(fetcher, settings.link_preview)


def get_link_preview_image_fetcher(
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> ImageFetcher:
    fetcher = SafeFetcher(outbound_policy_from_settings(settings))
    return SafeImageFetcher(fetcher, settings.link_preview)


@lru_cache
def get_link_preview_image_recoder() -> ImageRecoder:
    return PillowImageRecoder()


@lru_cache
def get_link_preview_image_cache() -> LinkPreviewImageCache:
    return ImageMemoryCache()


@lru_cache
def get_link_preview_log() -> LinkPreviewLogPort:
    return LinkPreviewLog(env=get_chat_settings().sura_env)


def get_link_preview_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
    page_fetcher: Annotated[PageFetcher, Depends(get_link_preview_page_fetcher)],
    image_fetcher: Annotated[ImageFetcher, Depends(get_link_preview_image_fetcher)],
    image_recoder: Annotated[ImageRecoder, Depends(get_link_preview_image_recoder)],
    image_cache: Annotated[LinkPreviewImageCache, Depends(get_link_preview_image_cache)],
    log: Annotated[LinkPreviewLogPort, Depends(get_link_preview_log)],
) -> LinkPreviewService:
    return LinkPreviewService(
        unit_of_work,
        settings.link_preview,
        outbound_policy_from_settings(settings),
        page_fetcher,
        image_fetcher,
        image_recoder,
        image_cache,
        log,
    )
