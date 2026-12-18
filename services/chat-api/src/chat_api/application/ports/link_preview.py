"""Portas da previa de link (SPEC-032, T052; ADR-051; pesquisa R5, R6, R8 e R9).

- `LinkPreviewRepository`: a tabela `link_previews`, na mesma sessao dos outros
  repositorios, para a ligacao ao envio entrar na transacao da mensagem (R9), e a
  `link_preview_image_fetches`, do limite da rota da imagem.
- `PageFetcher`: busca a pagina com as protecoes de R6 e devolve os dados ja lidos (R7).
- `ImageFetcher`: busca a imagem na origem com as mesmas protecoes (R8).
- `ImageRecoder`: confere e recodifica a imagem em JPEG (R8).
- `LinkPreviewImageCache`: a imagem ja recodificada na memoria da instancia, por
  `link_previews.id` (N9).

As falhas da busca saem como `LinkFetchError`, com a categoria so para o log; a imagem
recusada sai como `ImageRejectedError` (`chat_api.domain.link_preview`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from chat_api.domain.link_preview import AttachedLinkPreview, FetchedPage, LinkPreview


@dataclass(frozen=True, slots=True)
class LinkPreviewImageSource:
    """O que a rota da imagem precisa, depois da conferencia de quem ve."""

    link_preview_id: str
    image_source_url: str


class LinkPreviewRepository(Protocol):
    """Previas de link (`link_previews`) - modelo de dados da SPEC-032."""

    def add(self, preview: LinkPreview) -> None:
        """Grava o pedido, `ready` ou `unavailable` (todos contam no limite)."""
        ...

    def lock_requester(self, user_id: str) -> None:
        """Serializa, ate o fim da transacao, a contagem e a reserva dos pedidos de
        `user_id` (limite por minuto, N6) e das imagens que ele busca na origem."""
        ...

    def add_image_fetch(self, *, id: str, user_id: str, fetched_at: datetime) -> None:
        """Grava uma imagem buscada na origem por `user_id` (limite da rota da imagem)."""
        ...

    def count_image_fetches_since(self, user_id: str, since: datetime) -> int:
        """Imagens buscadas na origem por `user_id` desde `since`."""
        ...

    def count_requested_since(self, user_id: str, since: datetime) -> int:
        """Pedidos de `user_id` com `created_at` desde `since` (limite por minuto, N6)."""
        ...

    def mark_ready(self, preview: LinkPreview) -> None:
        """Passa a `ready`, com os dados de `preview`, a linha reservada com o mesmo `id`."""
        ...

    def attach_to_message(
        self,
        *,
        link_preview_id: str,
        message_id: str,
        author_user_id: str,
        message_first_link: str | None,
        now: datetime,
    ) -> AttachedLinkPreview | None:
        """Liga a previa a mensagem pelo `UPDATE` condicional do modelo de dados.

        Na transacao da mensagem, depois do `INSERT` dela. Devolve a previa ligada, ou
        `None` quando nenhuma linha confere (`chat_api.domain.link_preview.can_attach`):
        a mensagem sai sem previa, sem erro.
        """
        ...

    def detach_from_message(self, message_id: str, *, now: datetime) -> None:
        """Tira a previa da mensagem editada (SPEC-032, N12): `message_id` volta a nulo e
        `expires_at` recebe `now`, para a limpeza das nao usadas apaga-la (N13). Sem
        previa ligada, nada muda."""
        ...

    def for_messages(self, message_ids: Sequence[str]) -> dict[str, AttachedLinkPreview]:
        """A previa ligada de cada mensagem que tem uma, por `message_id`."""
        ...

    def image_source_for(
        self, link_preview_id: str, user_id: str, now: datetime
    ) -> LinkPreviewImageSource | None:
        """A origem da imagem, so para quem ve a previa (modelo de dados).

        Pendente: so quem pediu, e so ate `expires_at`. Da mensagem: participante com periodo vigente que
        entrou ate o envio (DEC-017 q3), e so com a mensagem nao excluida (SPEC-031). Sem imagem, sem acesso ou inexistente: `None`,
        a mesma resposta para todos (ADR-019).
        """
        ...

    def delete_expired_unattached(self, now: datetime) -> int:
        """Apaga as vencidas sem mensagem (rotina `chat-member-reconciliation`, N13)."""
        ...

    def delete_image_fetches_before(self, before: datetime) -> int:
        """Apaga as imagens buscadas antes de `before`, fora da janela do limite (mesma
        rotina)."""
        ...


class PageFetcher(Protocol):
    """Busca a pagina com as protecoes do ADR-051 e devolve os dados lidos."""

    def fetch_page(self, url: str) -> FetchedPage:
        """Levanta `LinkFetchError` em qualquer falha: bloqueio, tempo, tamanho, tipo
        ou erro HTTP. A pagina sem dados volta com `PageMetadata` vazio."""
        ...


class ImageFetcher(Protocol):
    """Busca a imagem da previa na origem, com as mesmas protecoes da pagina."""

    def fetch_image(self, url: str) -> bytes:
        """Os bytes da origem, ate o limite de tamanho; `LinkFetchError` na falha."""
        ...


class ImageRecoder(Protocol):
    """Confere o tipo pelo conteudo e recodifica em JPEG sem metadados."""

    def recode(self, data: bytes) -> bytes:
        """`ImageRejectedError` para SVG, outro tipo ou imagem grande demais."""
        ...


class LinkPreviewImageCache(Protocol):
    """Imagens ja recodificadas, na memoria da instancia, por `link_previews.id`."""

    def get(self, link_preview_id: str) -> bytes | None: ...

    def put(self, link_preview_id: str, image: bytes) -> None: ...
