from __future__ import annotations

import pytest
from sector_fixtures import FIXED_NOW, SECTOR_ADMIN, SectorContext, sector_principal
from sector_query_support import sector_query

from org_api.application.errors import (
    PermissionDeniedError,
    SectorAlreadyExistsError,
    UnknownJobTitlesError,
)
from org_api.domain.audit import AuditAction, AuditCategory
from org_api.domain.job_title import JobTitleRef
from org_api.domain.permissions import SECTORS_CREATE, SECTORS_READ
from org_api.domain.property import PropertyType
from org_api.domain.sector import SectorPresence, SectorStatus, SectorType

RECEPTIONIST = JobTitleRef("job-title-receptionist", "Recepcionista")
CONCIERGE = JobTitleRef("job-title-concierge", "Concierge")


def _create(ctx: SectorContext, name: str = "Recepção", job_title_ids: tuple[str, ...] = ()):
    return ctx.service.create(SECTOR_ADMIN, name, SectorType.OPERATIONAL, job_title_ids)


def test_CreateCadastraSetorAtivoESemPresenca(sector_ctx: SectorContext) -> None:
    view = _create(sector_ctx)

    assert view.sector.sector_id == "sector-1"
    assert view.sector.status is SectorStatus.ACTIVE
    assert view.sector.presence == ()
    assert view.sector.created_at == FIXED_NOW
    assert view.properties_count == 0
    assert view.collaborators_count is None
    assert view.job_titles == ()
    assert sector_ctx.repository.get_by_id("sector-1") == view.sector


@pytest.mark.parametrize("duplicate", ["Recepção", "RECEPÇÃO", "recepcao", "  Recepcão "])
def test_CreateRecusaNomeJaUsadoSemDiferenciarCaixaEAcento(
    sector_ctx: SectorContext,
    duplicate: str,
) -> None:
    _create(sector_ctx, "Recepção")

    with pytest.raises(SectorAlreadyExistsError):
        _create(sector_ctx, duplicate)


def test_CreateResolveOsCargosNaOrdemInformadaESemRepeticao(sector_ctx: SectorContext) -> None:
    sector_ctx.catalog.job_titles = {item.job_title_id: item for item in (RECEPTIONIST, CONCIERGE)}

    view = _create(
        sector_ctx,
        job_title_ids=("job-title-concierge", "job-title-receptionist", "job-title-concierge"),
    )

    assert view.job_titles == (CONCIERGE, RECEPTIONIST)
    assert sector_ctx.catalog.calls == [("job-title-concierge", "job-title-receptionist")]


def test_CreateRecusaCargoInexistenteSemGravarOSetor(sector_ctx: SectorContext) -> None:
    sector_ctx.catalog.job_titles = {RECEPTIONIST.job_title_id: RECEPTIONIST}

    with pytest.raises(UnknownJobTitlesError):
        _create(sector_ctx, job_title_ids=("job-title-receptionist", "job-title-inexistente"))

    assert sector_ctx.repository.list_page(sector_query()).total_items == 0
    assert sector_ctx.audit.list_events() == []


def test_CreateExigePermissaoDeCadastro(sector_ctx: SectorContext) -> None:
    with pytest.raises(PermissionDeniedError) as error:
        sector_ctx.service.create(
            sector_principal(SECTORS_READ),
            "Recepção",
            SectorType.OPERATIONAL,
            (),
        )

    assert error.value.required_permission == SECTORS_CREATE


def test_CreateRegistraEventoDeAuditoria(sector_ctx: SectorContext) -> None:
    view = sector_ctx.service.create(
        SECTOR_ADMIN,
        "Recepção",
        SectorType.OPERATIONAL,
        (),
        correlation_id="corr-1",
    )

    [event] = sector_ctx.audit.list_events()
    assert event.action is AuditAction.SECTOR_CREATED
    assert event.category is AuditCategory.REGISTRATION_CHANGES
    assert event.resource_type == "sector"
    assert event.resource_id == view.sector.sector_id
    assert event.user_id == "user-1"
    assert event.correlation_id == "corr-1"


def test_ListDevolvePaginaComTotais(sector_ctx: SectorContext) -> None:
    for name in ("Reservas", "Alimentos", "Governança"):
        _create(sector_ctx, name)

    result = sector_ctx.service.list(SECTOR_ADMIN, page=1, page_size=2)

    assert [view.sector.name for view in result.items] == ["Alimentos", "Governança"]
    assert (result.page, result.page_size, result.total_items, result.total_pages) == (
        1,
        2,
        3,
        2,
    )


def test_ListComPaginaAlemDaUltimaDevolveAUltimaPagina(sector_ctx: SectorContext) -> None:
    for name in ("Reservas", "Alimentos", "Governança"):
        _create(sector_ctx, name)

    result = sector_ctx.service.list(SECTOR_ADMIN, page=7, page_size=2)

    assert result.page == 2
    assert [view.sector.name for view in result.items] == ["Reservas"]


def test_ListVaziaMantemAPaginaPedida(sector_ctx: SectorContext) -> None:
    result = sector_ctx.service.list(SECTOR_ADMIN, page=2, page_size=10)

    assert result.items == ()
    assert (result.page, result.total_items, result.total_pages) == (2, 0, 0)


def test_ListNaoTrazOsCargos(sector_ctx: SectorContext) -> None:
    _create(sector_ctx)

    [view] = sector_ctx.service.list(SECTOR_ADMIN, page=1, page_size=10).items

    assert view.job_titles is None


def test_ListExigePermissaoDeLeitura(sector_ctx: SectorContext) -> None:
    with pytest.raises(PermissionDeniedError) as error:
        sector_ctx.service.list(sector_principal(SECTORS_CREATE), page=1, page_size=10)

    assert error.value.required_permission == SECTORS_READ


def test_FormOptionsDevolveOsTiposDeSetor(sector_ctx: SectorContext) -> None:
    assert sector_ctx.service.form_options(sector_principal(SECTORS_READ)) == (
        SectorType.OPERATIONAL,
        SectorType.ADMINISTRATIVE,
        SectorType.SUPPORT,
    )


def test_FormOptionsSemLeituraDeSetoresERecusado(sector_ctx: SectorContext) -> None:
    with pytest.raises(PermissionDeniedError) as error:
        sector_ctx.service.form_options(sector_principal(SECTORS_CREATE))

    assert error.value.required_permission == SECTORS_READ


class _Contagem:
    """Conta as chamadas a um metodo e repassa ao original."""

    def __init__(self, original) -> None:
        self._original = original
        self.chamadas = 0

    def __call__(self, *args, **kwargs):
        self.chamadas += 1
        return self._original(*args, **kwargs)


def _espionar(sector_ctx: SectorContext, monkeypatch: pytest.MonkeyPatch):
    leituras_por_setor = _Contagem(sector_ctx.type_sectors.types_of_sector)
    leituras_por_tipo = _Contagem(sector_ctx.type_sectors.get)
    contagens = _Contagem(sector_ctx.properties.count_by_type)
    monkeypatch.setattr(sector_ctx.type_sectors, "types_of_sector", leituras_por_setor)
    monkeypatch.setattr(sector_ctx.type_sectors, "get", leituras_por_tipo)
    monkeypatch.setattr(sector_ctx.properties, "count_by_type", contagens)
    return leituras_por_setor, leituras_por_tipo, contagens


def test_ListLeOsVinculosUmaVezPorPaginaEContaSoComSetorVinculado(
    sector_ctx: SectorContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    """TASK-ORG-015: sem N+1; uma leitura por tipo de propriedade, e nenhuma por setor."""

    ids = [
        sector_ctx.service.create(SECTOR_ADMIN, f"Setor {index}", SectorType.SUPPORT, ()).sector.sector_id
        for index in range(5)
    ]
    leituras_por_setor, leituras_por_tipo, contagens = _espionar(sector_ctx, monkeypatch)

    sector_ctx.service.list(SECTOR_ADMIN, page=1, page_size=10)

    assert leituras_por_setor.chamadas == 0
    assert leituras_por_tipo.chamadas == len(PropertyType)
    assert contagens.chamadas == 0

    sector_ctx.type_sectors.replace(PropertyType.HOTEL, (ids[2],), expected_version=1)
    leituras_por_tipo.chamadas = 0
    result = sector_ctx.service.list(SECTOR_ADMIN, page=1, page_size=10)

    assert leituras_por_setor.chamadas == 0
    assert leituras_por_tipo.chamadas == len(PropertyType)
    assert contagens.chamadas == 1
    assert [view.sector.presence for view in result.items if view.sector.sector_id == ids[2]] == [
        (SectorPresence.HOTELS,)
    ]
