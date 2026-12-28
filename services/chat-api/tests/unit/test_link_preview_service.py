"""Caso de uso da previa de link com portas simuladas (SPEC-032, T036; cenarios 2.2 e 2.3).

- endereco bloqueado responde `unavailable` sem chamar a busca (cenario 2.3);
- previa desligada responde `unavailable` sem buscar (N11);
- acima de 20 pedidos por minuto responde `unavailable` sem buscar (N6);
- o log `chat_link_preview_fetch` tem resultado, categoria e duracao, e nunca o endereco,
  o titulo nem a descricao (R13);
- a imagem: so quem ve, da memoria no segundo pedido, 404 unico em toda falha;
- acima de 60 imagens buscadas na origem por minuto, 404 sem buscar (decisao da Tech Lead
  de 2026-12-14); a memoria da instancia nao conta.
"""

from __future__ import annotations

import io
import json
import logging
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from link_preview_fakes import (
    PAGE_WITH_DATA,
    FakeImageFetcher,
    FakePageFetcher,
    InMemoryUnitOfWork,
    RecordingLinkPreviewLog,
    png_bytes,
)
from PIL import Image

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    InvalidFieldError,
)
from chat_api.application.link_preview_service import (
    LinkPreviewNotFoundError,
    LinkPreviewService,
)
from chat_api.domain.link_preview import (
    FetchFailureCategory,
    LinkFetchError,
    LinkPreviewStatus,
    PageMetadata,
)
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.domain.outbound_address import BlockReason, OutboundPolicy
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.link_preview.image_memory_cache import ImageMemoryCache
from chat_api.infrastructure.link_preview.link_preview_log import LinkPreviewLog
from chat_api.infrastructure.link_preview.pillow_image_recoder import PillowImageRecoder
from chat_api.settings import LinkPreviewSettings

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
URL = "https://exemplo.com.br/escala?token=segredo-do-link"
IMAGE_URL = PAGE_WITH_DATA.image_url
ANA = Principal(user_id="u-1", permissions=())
BRUNO = Principal(user_id="u-2", permissions=())


class _Clock:
    def __init__(self) -> None:
        self.now = NOW
        self.ticks = 0.0

    def wall(self) -> datetime:
        return self.now

    def monotonic(self) -> float:
        self.ticks += 0.05
        return self.ticks


def _service(
    *,
    settings: LinkPreviewSettings | None = None,
    pages: FakePageFetcher | None = None,
    images: FakeImageFetcher | None = None,
    policy: OutboundPolicy | None = None,
) -> tuple[LinkPreviewService, InMemoryUnitOfWork, FakePageFetcher, FakeImageFetcher,
           RecordingLinkPreviewLog, _Clock]:
    unit_of_work = InMemoryUnitOfWork()
    pages = pages or FakePageFetcher({URL: PAGE_WITH_DATA})
    images = images or FakeImageFetcher({IMAGE_URL: png_bytes()})
    log = RecordingLinkPreviewLog()
    clock = _Clock()
    counter = iter(range(1, 10_000))
    service = LinkPreviewService(
        unit_of_work,
        settings or LinkPreviewSettings(),
        policy or OutboundPolicy.build(blocked_hosts=("sura.example.com",)),
        pages,
        images,
        PillowImageRecoder(),
        ImageMemoryCache(),
        log,
        clock=clock.wall,
        monotonic=clock.monotonic,
        new_id=lambda: f"00000000-0000-4000-8000-{next(counter):012d}",
    )
    return service, unit_of_work, pages, images, log, clock


def test_pagina_com_dados_vira_ready_com_validade_de_60_minutos() -> None:
    service, unit_of_work, pages, _, log, _ = _service()

    result = service.create_link_preview(ANA, URL, correlation_id="corr-1")

    assert result.status is LinkPreviewStatus.READY
    assert result.url == URL
    assert result.preview is not None
    assert result.preview.title == "Escala da semana"
    assert result.preview.has_image is True
    assert result.expires_at == NOW + timedelta(seconds=3600)
    assert pages.calls == [URL]
    [row] = unit_of_work.link_previews.rows.values()
    assert row.status is LinkPreviewStatus.READY
    assert row.requested_by_user_id == "u-1"
    assert row.image_source_url == IMAGE_URL
    assert log.fetches[0]["result"] is LinkPreviewStatus.READY
    assert log.fetches[0]["category"] is None
    assert log.fetches[0]["correlation_id"] == "corr-1"


@pytest.mark.parametrize(
    ("url", "reason"),
    [
        ("http://10.0.0.5/admin", BlockReason.PRIVATE_ADDRESS),
        ("http://169.254.169.254/latest/meta-data", BlockReason.PRIVATE_ADDRESS),
        ("https://exemplo.com.br:8443/", BlockReason.PORT),
        ("https://app.sura.example.com/", BlockReason.SURA_HOST),
    ],
    ids=["rede-privada", "metadados-da-nuvem", "porta", "servidor-do-sura"],
)
def test_cenario_2_3_endereco_bloqueado_nao_chama_a_busca(url: str, reason: BlockReason) -> None:
    service, unit_of_work, pages, _, log, _ = _service()

    result = service.create_link_preview(ANA, url, correlation_id=None)

    assert result.status is LinkPreviewStatus.UNAVAILABLE
    assert result.preview is None and result.expires_at is None
    assert pages.calls == []
    # A indisponivel fica gravada, sem dados, e conta no limite (N6).
    [row] = unit_of_work.link_previews.rows.values()
    assert row.status is LinkPreviewStatus.UNAVAILABLE
    assert (row.title, row.description, row.site_name, row.image_source_url) == (
        None,
        None,
        None,
        None,
    )
    assert log.fetches[0]["category"] is FetchFailureCategory.BLOCKED
    assert log.fetches[0]["block_reason"] is reason


@pytest.mark.parametrize(
    "failure",
    [
        LinkFetchError(FetchFailureCategory.TIMEOUT),
        LinkFetchError(FetchFailureCategory.HTTP_ERROR, redirects=2),
        LinkFetchError(FetchFailureCategory.NOT_HTML),
        LinkFetchError(FetchFailureCategory.BLOCKED, block_reason=BlockReason.PRIVATE_ADDRESS),
    ],
    ids=["tempo", "erro-http", "nao-html", "resolveu-para-interno"],
)
def test_cenario_2_2_falha_da_busca_vira_unavailable(failure: LinkFetchError) -> None:
    service, unit_of_work, _, _, log, _ = _service(pages=FakePageFetcher({URL: failure}))

    result = service.create_link_preview(ANA, URL, correlation_id=None)

    assert result.status is LinkPreviewStatus.UNAVAILABLE
    assert len(unit_of_work.link_previews.rows) == 1
    assert log.fetches[0]["category"] is failure.category
    assert log.fetches[0]["redirects"] == failure.redirects


def test_cenario_2_2_pagina_sem_dados_vira_unavailable() -> None:
    only_site = PageMetadata(site_name="exemplo.com.br")
    service, _, _, _, log, _ = _service(pages=FakePageFetcher({URL: only_site}))

    result = service.create_link_preview(ANA, URL, correlation_id=None)

    assert result.status is LinkPreviewStatus.UNAVAILABLE
    assert log.fetches[0]["category"] is FetchFailureCategory.NO_DATA


def test_previa_desligada_nao_busca_nem_grava() -> None:
    service, unit_of_work, pages, _, log, _ = _service(
        settings=LinkPreviewSettings(enabled=False)
    )

    result = service.create_link_preview(ANA, URL, correlation_id=None)

    assert result.status is LinkPreviewStatus.UNAVAILABLE
    assert pages.calls == []
    assert unit_of_work.link_previews.rows == {}
    assert log.fetches[0]["category"] is FetchFailureCategory.DISABLED


def test_acima_de_20_pedidos_por_minuto_nao_busca() -> None:
    service, unit_of_work, pages, _, log, clock = _service()
    for _ in range(20):
        assert service.create_link_preview(ANA, URL, correlation_id=None).status is (
            LinkPreviewStatus.READY
        )

    result = service.create_link_preview(ANA, URL, correlation_id=None)

    assert result.status is LinkPreviewStatus.UNAVAILABLE
    assert len(pages.calls) == 20
    assert len(unit_of_work.link_previews.rows) == 20
    assert log.fetches[-1]["category"] is FetchFailureCategory.RATE_LIMITED
    # Outra pessoa tem o proprio limite, e o minuto seguinte libera de novo.
    assert service.create_link_preview(BRUNO, URL, correlation_id=None).status is (
        LinkPreviewStatus.READY
    )
    clock.now = NOW + timedelta(seconds=61)
    assert service.create_link_preview(ANA, URL, correlation_id=None).status is (
        LinkPreviewStatus.READY
    )


def test_os_indisponiveis_tambem_contam_no_limite() -> None:
    service, _, pages, _, _, _ = _service(
        pages=FakePageFetcher({URL: LinkFetchError(FetchFailureCategory.TIMEOUT)})
    )
    for _ in range(20):
        service.create_link_preview(ANA, URL, correlation_id=None)

    service.create_link_preview(ANA, URL, correlation_id=None)

    assert len(pages.calls) == 20


def test_colaborador_inativo_no_chat_recebe_409_sem_buscar() -> None:
    service, unit_of_work, pages, _, _, _ = _service()
    unit_of_work.members.states["u-1"] = MemberState(MemberStatus.INACTIVE, None, NOW)

    with pytest.raises(ConversationActionNotAllowedError):
        service.create_link_preview(ANA, URL, correlation_id=None)

    assert pages.calls == []


def test_colaborador_ativo_ou_ainda_sem_registro_pode_pedir() -> None:
    service, unit_of_work, _, _, _, _ = _service()
    unit_of_work.members.states["u-1"] = MemberState(MemberStatus.ACTIVE, None, NOW)

    assert service.create_link_preview(ANA, URL, correlation_id=None).status is (
        LinkPreviewStatus.READY
    )
    assert service.create_link_preview(BRUNO, URL, correlation_id=None).status is (
        LinkPreviewStatus.READY
    )


@pytest.mark.parametrize(
    "url",
    ["ftp://exemplo.com.br/arquivo", "https://", "exemplo.com.br", "javascript:alert(1)",
     "https://" + "a" * 2041, "http://[::1"],
    ids=["ftp", "sem-servidor", "sem-esquema", "javascript", "acima-de-2048", "ilegivel"],
)
def test_url_invalida_responde_400_em_url(url: str) -> None:
    service, _, pages, _, _, _ = _service()

    with pytest.raises(InvalidFieldError) as caught:
        service.create_link_preview(ANA, url, correlation_id=None)

    assert caught.value.field == "url"
    assert pages.calls == []


def test_log_da_busca_nao_leva_endereco_titulo_nem_descricao() -> None:
    stream = io.StringIO()
    logger = logging.getLogger("teste.previa.log")
    logger.handlers = [logging.StreamHandler(stream)]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    unit_of_work = InMemoryUnitOfWork()
    service = LinkPreviewService(
        unit_of_work,
        LinkPreviewSettings(),
        OutboundPolicy.build(),
        FakePageFetcher({URL: PAGE_WITH_DATA}),
        FakeImageFetcher(),
        PillowImageRecoder(),
        ImageMemoryCache(),
        LinkPreviewLog(env="test", logger=logger),
    )

    service.create_link_preview(ANA, URL, correlation_id="corr-9")
    service.create_link_preview(ANA, "http://10.0.0.1/segredo", correlation_id="corr-9")

    lines = [json.loads(line) for line in stream.getvalue().splitlines()]
    assert [line["eventType"] for line in lines] == ["chat_link_preview_fetch"] * 2
    assert lines[0]["result"] == "ready"
    assert "durationMs" in lines[0] and "redirects" in lines[0]
    assert lines[1]["result"] == "unavailable"
    assert lines[1]["category"] == "blocked"
    assert lines[1]["blockReason"] == "privateAddress"
    assert all(line["correlationId"] == "corr-9" for line in lines)
    raw = stream.getvalue()
    for secret in ("exemplo.com.br", "segredo", "10.0.0.1", "Escala da semana", "Plantões"):
        assert secret not in raw


def _ready_preview(service: LinkPreviewService, principal: Principal = ANA) -> str:
    result = service.create_link_preview(principal, URL, correlation_id=None)
    assert result.preview is not None
    return result.preview.id


def test_imagem_da_previa_pendente_so_para_quem_pediu() -> None:
    service, _, _, images, _, _ = _service()
    preview_id = _ready_preview(service)

    image = service.get_link_preview_image(ANA, preview_id, correlation_id=None)

    with Image.open(io.BytesIO(image)) as decoded:
        assert decoded.format == "JPEG"
    with pytest.raises(LinkPreviewNotFoundError):
        service.get_link_preview_image(BRUNO, preview_id, correlation_id=None)
    assert images.calls == [IMAGE_URL]


def test_imagem_da_previa_da_mensagem_para_quem_ve_a_mensagem() -> None:
    service, unit_of_work, _, _, _, _ = _service()
    preview_id = _ready_preview(service)
    repository = unit_of_work.link_previews
    repository.rows[preview_id] = replace(repository.rows[preview_id], message_id="msg-1")
    repository.visible_to["msg-1"] = {"u-2"}

    assert service.get_link_preview_image(BRUNO, preview_id, correlation_id=None)
    with pytest.raises(LinkPreviewNotFoundError):
        # Quem pediu, sem ver a mensagem, nao ve mais a imagem.
        service.get_link_preview_image(ANA, preview_id, correlation_id=None)


def test_segundo_pedido_da_imagem_sai_da_memoria_sem_nova_busca() -> None:
    service, _, _, images, log, _ = _service()
    preview_id = _ready_preview(service)

    first = service.get_link_preview_image(ANA, preview_id, correlation_id=None)
    second = service.get_link_preview_image(ANA, preview_id, correlation_id=None)

    assert first == second
    assert images.calls == [IMAGE_URL]
    assert [entry["from_cache"] for entry in log.images] == [False, True]


def test_conferencia_de_quem_ve_vem_antes_da_memoria() -> None:
    service, _, _, images, _, _ = _service()
    preview_id = _ready_preview(service)
    service.get_link_preview_image(ANA, preview_id, correlation_id=None)

    with pytest.raises(LinkPreviewNotFoundError):
        service.get_link_preview_image(BRUNO, preview_id, correlation_id=None)

    assert images.calls == [IMAGE_URL]


@pytest.mark.parametrize(
    ("image", "category"),
    [
        (LinkFetchError(FetchFailureCategory.TIMEOUT), "timeout"),
        (LinkFetchError(FetchFailureCategory.TOO_LARGE), "tooLarge"),
        (b"<svg xmlns='http://www.w3.org/2000/svg'></svg>", "imageRejected"),
        (b"<html>nao e imagem</html>", "imageRejected"),
    ],
    ids=["tempo", "grande", "svg", "html"],
)
def test_falha_da_imagem_responde_404_unico(image: bytes | LinkFetchError, category: str) -> None:
    service, _, _, _, log, _ = _service(images=FakeImageFetcher({IMAGE_URL: image}))
    preview_id = _ready_preview(service)

    with pytest.raises(LinkPreviewNotFoundError):
        service.get_link_preview_image(ANA, preview_id, correlation_id=None)

    assert log.images[-1]["served"] is False
    assert log.images[-1]["category"] == category


def test_previa_sem_imagem_inexistente_ou_desligada_responde_404() -> None:
    no_image = PageMetadata(title="Só título")
    service, _, _, images, _, _ = _service(pages=FakePageFetcher({URL: no_image}))
    preview_id = _ready_preview(service)

    for value in (preview_id, "00000000-0000-4000-8000-999999999999", "nao-e-uuid"):
        with pytest.raises(LinkPreviewNotFoundError):
            service.get_link_preview_image(ANA, value, correlation_id=None)
    assert images.calls == []

    disabled, unit_of_work, _, disabled_images, _, _ = _service(
        settings=LinkPreviewSettings(enabled=False)
    )
    with pytest.raises(LinkPreviewNotFoundError):
        disabled.get_link_preview_image(ANA, preview_id, correlation_id=None)
    assert unit_of_work.opened == 0
    assert disabled_images.calls == []


def test_pedidos_simultaneos_nao_passam_do_limite() -> None:
    # Revisao da SPEC-032: a contagem e a gravacao ficavam em transacoes separadas, com a
    # busca no meio; os pedidos em andamento liam a mesma contagem e passavam do limite.
    class _ReentrantPages(FakePageFetcher):
        def fetch_page(self, url: str):  # type: ignore[override]
            if len(self.calls) == 0:
                self.calls.append(url)
                # Enquanto a primeira busca esta em andamento, chegam mais 25 pedidos.
                for _ in range(25):
                    service.create_link_preview(ANA, URL, correlation_id=None)
                return FakePageFetcher.fetch_page(self, url)
            return super().fetch_page(url)

    pages = _ReentrantPages({URL: PAGE_WITH_DATA})
    service, unit_of_work, _, _, _, _ = _service(pages=pages)

    assert service.create_link_preview(ANA, URL, correlation_id=None).status is (
        LinkPreviewStatus.READY
    )

    assert len(pages.calls) == 20 + 1  # a primeira busca aparece duas vezes em `calls`
    assert len(unit_of_work.link_previews.rows) == 20
    assert unit_of_work.link_previews.locked_requesters.count(ANA.user_id) == 26
    assert all(
        row.status is LinkPreviewStatus.READY for row in unit_of_work.link_previews.rows.values()
    )


def test_imagem_da_previa_pendente_vencida_responde_404() -> None:
    # Revisao da SPEC-032: a imagem da previa pendente seguia servida depois de
    # `expires_at`, ate a rotina de limpeza apagar a linha.
    service, _, _, images, _, clock = _service()
    preview = service.create_link_preview(ANA, URL, correlation_id=None).preview
    assert preview is not None

    clock.now = NOW + timedelta(seconds=LinkPreviewSettings().ttl_seconds + 1)

    with pytest.raises(LinkPreviewNotFoundError):
        service.get_link_preview_image(ANA, preview.id, correlation_id=None)
    assert images.calls == []


def _ready_previews(
    service: LinkPreviewService, pages: FakePageFetcher, count: int
) -> list[str]:
    ids = []
    for index in range(count):
        url = f"https://exemplo.com.br/escala-{index}"
        pages.pages[url] = PAGE_WITH_DATA
        result = service.create_link_preview(ANA, url, correlation_id=None)
        assert result.preview is not None
        ids.append(result.preview.id)
    return ids


def test_acima_do_limite_de_imagens_responde_404_sem_buscar() -> None:
    service, unit_of_work, pages, images, log, clock = _service(
        settings=LinkPreviewSettings(max_per_minute=100, image_max_per_minute=3)
    )
    first, second, third, fourth = _ready_previews(service, pages, 4)

    for preview_id in (first, second, third):
        assert service.get_link_preview_image(ANA, preview_id, correlation_id=None)
    with pytest.raises(LinkPreviewNotFoundError):
        service.get_link_preview_image(ANA, fourth, correlation_id=None)

    assert len(images.calls) == 3
    assert log.images[-1] == {
        "served": False,
        "category": "rateLimited",
        "from_cache": False,
        "duration_ms": log.images[-1]["duration_ms"],
        "correlation_id": None,
    }
    assert len(unit_of_work.link_previews.image_fetches) == 3
    assert unit_of_work.link_previews.locked_requesters.count(ANA.user_id) >= 4
    # A que ja esta na memoria continua servida, sem contar.
    assert service.get_link_preview_image(ANA, first, correlation_id=None)
    assert len(unit_of_work.link_previews.image_fetches) == 3
    # Passado o minuto, volta a buscar.
    clock.now = NOW + timedelta(minutes=1, seconds=1)
    assert service.get_link_preview_image(ANA, fourth, correlation_id=None)
    assert len(images.calls) == 4


def test_limite_de_imagens_e_por_colaborador() -> None:
    service, unit_of_work, _, images, _, _ = _service(
        settings=LinkPreviewSettings(image_max_per_minute=1)
    )
    preview_id = _ready_preview(service)
    repository = unit_of_work.link_previews
    repository.rows[preview_id] = replace(repository.rows[preview_id], message_id="msg-1")
    repository.visible_to["msg-1"] = {"u-1", "u-2"}
    # Busca contada para Bruno, sem guardar na memoria: a de Ana nao e afetada.
    repository.add_image_fetch(id="x", user_id="u-2", fetched_at=NOW)

    with pytest.raises(LinkPreviewNotFoundError):
        service.get_link_preview_image(BRUNO, preview_id, correlation_id=None)
    assert service.get_link_preview_image(ANA, preview_id, correlation_id=None)
    assert images.calls == [IMAGE_URL]


def test_limite_de_imagens_padrao_e_60() -> None:
    service, _, pages, images, _, _ = _service(settings=LinkPreviewSettings(max_per_minute=100))
    ids = _ready_previews(service, pages, 61)

    for preview_id in ids[:60]:
        assert service.get_link_preview_image(ANA, preview_id, correlation_id=None)
    with pytest.raises(LinkPreviewNotFoundError):
        service.get_link_preview_image(ANA, ids[60], correlation_id=None)
    assert len(images.calls) == 60
