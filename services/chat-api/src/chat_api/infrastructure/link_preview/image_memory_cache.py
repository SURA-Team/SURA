"""Imagens da previa ja recodificadas, na memoria da instancia (SPEC-032, T055; N9).

Por `link_previews.id`, por 10 minutos e ate 32 MB no total. Quando passa do total, sai
a usada ha mais tempo. Nada vai ao disco nem ao banco (pesquisa, R8). Seguro para uso
por varias *threads*.
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from collections.abc import Callable

DEFAULT_TTL_SECONDS = 600.0
DEFAULT_MAX_BYTES = 32 * 1024 * 1024


class ImageMemoryCache:
    """`LinkPreviewImageCache` em memoria, com validade e limite de bytes."""

    def __init__(
        self,
        *,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        max_bytes: int = DEFAULT_MAX_BYTES,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._ttl_seconds = ttl_seconds
        self._max_bytes = max_bytes
        self._clock = clock
        self._items: OrderedDict[str, tuple[float, bytes]] = OrderedDict()
        self._total_bytes = 0
        self._lock = threading.Lock()

    @property
    def total_bytes(self) -> int:
        return self._total_bytes

    def get(self, link_preview_id: str) -> bytes | None:
        with self._lock:
            item = self._items.get(link_preview_id)
            if item is None:
                return None
            expires_at, image = item
            if expires_at <= self._clock():
                self._remove(link_preview_id)
                return None
            self._items.move_to_end(link_preview_id)
            return image

    def put(self, link_preview_id: str, image: bytes) -> None:
        if len(image) > self._max_bytes:
            return
        with self._lock:
            if link_preview_id in self._items:
                self._remove(link_preview_id)
            self._drop_expired()
            while self._items and self._total_bytes + len(image) > self._max_bytes:
                self._remove(next(iter(self._items)))
            self._items[link_preview_id] = (self._clock() + self._ttl_seconds, image)
            self._total_bytes += len(image)

    def _remove(self, link_preview_id: str) -> None:
        _, image = self._items.pop(link_preview_id)
        self._total_bytes -= len(image)

    def _drop_expired(self) -> None:
        now = self._clock()
        for key in [key for key, (expires_at, _) in self._items.items() if expires_at <= now]:
            self._remove(key)
