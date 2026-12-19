"""URLs de leitura de varias fotos no Servico de Arquivos (ADR-015).

Usado na escolha do responsavel (SPEC-035, D5) e nas pessoas da tarefa (SPEC-036, D10).
"""

from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.photo_urls import PhotoUrls

# `issueFileReadUrl` recebe um arquivo por chamada: as fotos saem em paralelo.
PHOTO_URL_WORKERS = 8


def issue_photo_urls(
    photos: PhotoUrls,
    file_ids: Iterable[str],
    access_token: str | None,
    correlation_id: str | None,
) -> dict[str, str]:
    """`{ arquivo: URL }`, uma chamada por arquivo distinto; a que falha fica de fora."""

    unique_ids = sorted(set(file_ids))
    if not unique_ids:
        return {}
    with ThreadPoolExecutor(max_workers=min(PHOTO_URL_WORKERS, len(unique_ids))) as pool:
        pending = {
            file_id: pool.submit(photos.issue_read_url, file_id, access_token, correlation_id)
            for file_id in unique_ids
        }
    urls: dict[str, str] = {}
    for file_id, future in pending.items():
        try:
            url = future.result()
        except DependencyUnavailableError:
            # Sem Arquivos, a foto sai sem URL; o circuit breaker apressa as demais.
            continue
        if url is not None:
            urls[file_id] = url
    return urls
