"""Construtores dos itens do historico (SPEC-012, T003; research D4 a D7)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from itertools import count

import pytest

from org_api.domain.history import (
    FieldChange,
    HistoryAction,
    HistoryActor,
    HistoryContext,
    HistoryEntry,
    HistoryOrigin,
    HistoryReference,
    PrimaryManagers,
    job_title_entries,
    job_title_parent_entries,
    property_entries,
    property_managers_entries,
    property_type_sectors_entries,
    sector_entries,
    sector_job_titles_entries,
    sector_managers_entries,
)
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.property import (
    Property,
    PropertyData,
    PropertyStatus,
    PropertyType,
)
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import (
    ENDED_PROPERTY_INACTIVATED,
    ENDED_SECTOR_REMOVED_FROM_TYPE,
    ENDED_USER_INACTIVATED,
    ENDED_USER_TRANSFERRED,
)
from org_api.domain.scope import HistoryTarget
from org_api.domain.sector import Sector, SectorType

BEFORE = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
ACTOR = HistoryActor("user-1", "Marina Souza")

RECEPCAO = HistoryReference("s-1", "Recepcao")
COZINHA = HistoryReference("s-2", "Cozinha")
LAZER = HistoryReference("s-3", "Lazer")
GERENTE = HistoryReference("c-1", "Gerente")
AUXILIAR = HistoryReference("c-2", "Auxiliar")
CHEFE = HistoryReference("c-3", "Chefe")


def _context(user_names: dict[str, str | None] | None = None) -> HistoryContext:
    numbers = count(1)

    return HistoryContext(
        actor=ACTOR,
        occurred_at=NOW,
        new_entry_id=lambda: f"item-{next(numbers)}",
        user_names=user_names or {},
    )


def _managers(*user_ids: str) -> tuple[PropertyManagerAssignment, ...]:
    """O primeiro e o principal."""

    return tuple(
        PropertyManagerAssignment(user_id, primary=position == 0, started_at=BEFORE)
        for position, user_id in enumerate(user_ids)
    )


def _property(**changes) -> Property:
    data = PropertyData(
        name="Hotel Centro",
        document="11111111000111",
        type=PropertyType.HOTEL,
        status=PropertyStatus.ACTIVE,
        state_code="PR",
        city="Curitiba",
        zip_code="80000100",
        address_line="Rua A, 1",
        managers=_managers("user-a"),
    )

    return Property("p-1", "PRO-0001", replace(data, **changes), BEFORE, BEFORE)


def _edited(prop: Property, **changes) -> Property:
    return prop.with_data(replace(prop.data, **changes), updated_at=NOW)


def _sector() -> Sector:
    return Sector.new("s-1", "Recepcao", SectorType.OPERATIONAL, BEFORE, "SET-0001")


def _job_title() -> JobTitle:
    return JobTitle.new("c-1", "CAR-0001", JobTitleData("Recepcionista"), BEFORE)


def _summary(entries: tuple[HistoryEntry, ...]) -> list[tuple[str, HistoryOrigin | None]]:
    return [(entry.action.value, entry.origin) for entry in entries]


# Cadastro, inativacao e reativacao (D5).


def test_CadastroGeraCreatedSemCamposNosTresRegistros() -> None:
    [of_property] = property_entries(_context(), None, _property())
    [of_sector] = sector_entries(_context(), None, _sector())
    [of_job_title] = job_title_entries(_context(), None, _job_title())

    assert [entry.action for entry in (of_property, of_sector, of_job_title)] == [
        HistoryAction.CREATED
    ] * 3
    assert (of_property.changes, of_sector.changes, of_job_title.changes) == ((), (), ())
    assert (of_property.target, of_property.property_id) == (HistoryTarget.PROPERTY, "p-1")
    assert (of_sector.target, of_sector.sector_id) == (HistoryTarget.SECTOR, "s-1")
    assert (of_job_title.target, of_job_title.job_title_id) == (HistoryTarget.JOB_TITLE, "c-1")


def test_ItemTrazAutorInstanteEIdentificadorSemMotivoNemOrigem() -> None:
    [entry] = property_entries(_context(), None, _property())

    assert entry == HistoryEntry(
        entry_id="item-1",
        target=HistoryTarget.PROPERTY,
        action=HistoryAction.CREATED,
        occurred_at=NOW,
        actor=ACTOR,
        property_id="p-1",
    )


def test_InativacaoDaPropriedadeGeraInactivatedEManagersChangedComOrigem() -> None:
    current = _property()

    status, managers = property_entries(
        _context({"user-a": "Ana"}), current, current.inactivate(updated_at=NOW)
    )

    assert (status.action, status.changes, status.origin) == (HistoryAction.INACTIVATED, (), None)
    assert managers.action is HistoryAction.MANAGERS_CHANGED
    assert managers.origin is HistoryOrigin.PROPERTY_INACTIVATED
    assert managers.changes == (
        FieldChange(
            "managers",
            ["user-a"],
            [],
            (HistoryReference("user-a", "Ana"),),
            (),
            PrimaryManagers("user-a", None),
        ),
    )


def test_ReativacaoDaPropriedadeGeraActivatedEManagersChangedSemOrigem() -> None:
    inactive = _property().inactivate(updated_at=BEFORE)

    entries = property_entries(
        _context(), inactive, inactive.activate(_managers("user-b"), updated_at=NOW)
    )

    assert _summary(entries) == [("activated", None), ("managersChanged", None)]
    assert entries[0].changes == ()
    assert entries[1].changes[0].previous_value == []
    assert entries[1].changes[0].new_value == ["user-b"]


def test_InativacaoEReativacaoDoSetorEDoCargoNaoTrazemCampos() -> None:
    sector, job_title = _sector(), _job_title()
    inactive_sector, inactive_job_title = sector.inactivated(NOW), job_title.inactivate(NOW)

    for entries, action in (
        (sector_entries(_context(), sector, inactive_sector), "inactivated"),
        (sector_entries(_context(), inactive_sector, inactive_sector.activated(NOW)), "activated"),
        (job_title_entries(_context(), job_title, inactive_job_title), "inactivated"),
        (
            job_title_entries(_context(), inactive_job_title, inactive_job_title.activate(NOW)),
            "activated",
        ),
    ):
        assert _summary(entries) == [(action, None)]
        assert entries[0].changes == ()


# Edicao: so os campos da lista fechada que mudaram (D5).


def test_EdicaoDaPropriedadeTrazSoOsCamposMudadosComOsDoisValores() -> None:
    current = _property(phone="4133334444")

    [entry] = property_entries(
        _context(), current, _edited(current, name="Hotel Central", phone=None)
    )

    assert entry.action is HistoryAction.UPDATED
    assert entry.changes == (
        FieldChange("name", "Hotel Centro", "Hotel Central"),
        FieldChange("phone", "4133334444", None),
    )


def test_EdicaoDeTodosOsCamposDaPropriedadeSegueAListaFechada() -> None:
    current = _property()
    edited = _edited(
        current,
        name="b",
        document="22222222000122",
        zip_code="b",
        state_code="SC",
        city="b",
        address_line="b",
        phone="b",
        email="b",
        notes="b",
        photo_file_id="b",
        photo_description="b",
    )

    [entry] = property_entries(_context(), current, edited)

    # Versao, datas, nome normalizado e tipo ficam de fora.
    assert [change.field for change in entry.changes] == [
        "name",
        "document",
        "zipCode",
        "stateCode",
        "city",
        "addressLine",
        "phone",
        "email",
        "notes",
        "photoFileId",
        "photoDescription",
    ]


def test_EdicaoSemMudancaNaoGeraItem() -> None:
    prop, sector, job_title = _property(), _sector(), _job_title()

    # A versao e a data de alteracao sobem mesmo assim.
    assert property_entries(_context(), prop, _edited(prop)) == ()
    assert sector_entries(_context(), sector, sector.edited(sector.name, sector.type, NOW)) == ()
    assert job_title_entries(_context(), job_title, job_title.with_data(job_title.data, NOW)) == ()


def test_EdicaoDeDadosEResponsaveisGeraUmItemPorAcaoNoMesmoInstante() -> None:
    current = _property()

    entries = property_entries(
        _context(), current, _edited(current, city="Londrina", managers=_managers("user-b"))
    )

    assert _summary(entries) == [("updated", None), ("managersChanged", None)]
    assert [change.field for change in entries[0].changes] == ["city"]
    assert {entry.occurred_at for entry in entries} == {NOW}
    assert [entry.entry_id for entry in entries] == ["item-1", "item-2"]


def test_EdicaoDoSetorEDoCargo() -> None:
    sector, job_title = _sector(), _job_title()

    [of_sector] = sector_entries(
        _context(), sector, sector.edited("Portaria", SectorType.SUPPORT, NOW)
    )
    [of_job_title] = job_title_entries(
        _context(),
        job_title,
        job_title.with_data(JobTitleData("Concierge", "Atende o hospede"), NOW),
    )

    assert of_sector.changes == (
        FieldChange("name", "Recepcao", "Portaria"),
        FieldChange("type", "operational", "support"),
    )
    assert of_job_title.changes == (
        FieldChange("name", "Recepcionista", "Concierge"),
        FieldChange("description", None, "Atende o hospede"),
    )


def test_LinhaTravadaDiferenteDaLidaPeloServicoEntraInteiraNoHistorico() -> None:
    """O cargo nao tem versao: a linha travada pode estar inativa quando uma edicao, montada
    com a leitura antiga, a grava de volta como ativa. Os dois efeitos sao registrados."""

    job_title = _job_title()

    entries = job_title_entries(
        _context(),
        job_title.inactivate(NOW),
        job_title.with_data(JobTitleData("Concierge"), NOW + timedelta(seconds=1)),
    )

    assert _summary(entries) == [("activated", None), ("updated", None)]


# Responsaveis (D4, D5 e D7).


def test_ResponsaveisComOPrincipalPrimeiroEOsDemaisPeloIdentificador() -> None:
    [entry] = property_managers_entries(
        _context({"user-a": "Ana", "user-b": "Bruno", "user-c": None}),
        "p-1",
        _managers("user-c", "user-b", "user-a"),
        _managers("user-b", "user-c"),
        HistoryOrigin.USER_TRANSFERRED,
    )

    [change] = entry.changes
    assert change.previous_value == ["user-c", "user-a", "user-b"]
    assert change.new_value == ["user-b", "user-c"]
    # Os nomes seguem a ordem dos valores; sem nome, a referencia fica com o nome nulo.
    assert change.previous_references == (
        HistoryReference("user-c", None),
        HistoryReference("user-a", "Ana"),
        HistoryReference("user-b", "Bruno"),
    )
    assert entry.origin is HistoryOrigin.USER_TRANSFERRED


def test_ResponsavelForaDosNomesObtidosFicaComONomeNulo() -> None:
    [entry] = property_managers_entries(_context(), "p-1", (), _managers("user-z"))

    assert entry.changes[0].new_references == (HistoryReference("user-z", None),)


def test_SoAOrdemDosAdicionaisNaoEMudanca() -> None:
    before = _managers("user-a", "user-b", "user-c")
    after = _managers("user-a", "user-c", "user-b")

    assert property_managers_entries(_context(), "p-1", before, after) == ()


def test_TrocaSoDoPrincipalGeraItemNoSetorNaPropriedade() -> None:
    [entry] = sector_managers_entries(
        _context(), "p-1", "s-1", _managers("user-a", "user-b"), _managers("user-b", "user-a")
    )

    assert entry.target is HistoryTarget.PROPERTY_SECTOR
    assert (entry.property_id, entry.sector_id, entry.job_title_id) == ("p-1", "s-1", None)
    assert entry.changes[0].previous_value == ["user-a", "user-b"]
    assert entry.changes[0].new_value == ["user-b", "user-a"]


def test_DefinirOPrincipalDeUmaListaSemPrincipalGeraItem() -> None:
    """A lista do setor pode ficar sem principal (RN-ORG-47): a troca seguinte e registrada
    mesmo que os identificadores saiam na mesma ordem (FR-016), e o item diz que antes nao
    havia principal (D17)."""

    without_primary = (PropertyManagerAssignment("user-a"), PropertyManagerAssignment("user-b"))

    entries = sector_managers_entries(
        _context(), "p-1", "s-1", without_primary, _managers("user-a", "user-b")
    )

    assert _summary(entries) == [("managersChanged", None)]
    [change] = entries[0].changes
    assert change.previous_value == change.new_value == ["user-a", "user-b"]
    assert change.primary == PrimaryManagers(None, "user-a")


def test_ItemGuardaOPrincipalAntesEDepois() -> None:
    """O principal vem gravado, e nao deduzido da primeira posicao (D17)."""

    [entry] = sector_managers_entries(
        _context(), "p-1", "s-1", _managers("user-a", "user-b"), _managers("user-b", "user-a")
    )

    assert entry.changes[0].primary == PrimaryManagers("user-a", "user-b")


def test_EncerrarOPrincipalDoSetorDeixaODepoisSemPrincipal() -> None:
    """Efeito automatico que retira o principal e deixa os demais sem principal (RN-ORG-47):
    o primeiro da lista nova nao e o principal (D17)."""

    after = (PropertyManagerAssignment("user-b"), PropertyManagerAssignment("user-c"))

    [entry] = sector_managers_entries(
        _context(),
        "p-1",
        "s-1",
        _managers("user-a", "user-b", "user-c"),
        after,
        HistoryOrigin.USER_TRANSFERRED,
    )

    [change] = entry.changes
    assert change.new_value == ["user-b", "user-c"]
    assert change.primary == PrimaryManagers("user-a", None)


def test_ListaDeResponsaveisIgualNaoGeraItem() -> None:
    managers = _managers("user-a", "user-b")

    assert sector_managers_entries(_context(), "p-1", "s-1", managers, managers) == ()


def test_OrigensDosEncerramentosSaoOsMotivosDaAuditoria() -> None:
    assert {
        ENDED_USER_TRANSFERRED,
        ENDED_USER_INACTIVATED,
        ENDED_PROPERTY_INACTIVATED,
        ENDED_SECTOR_REMOVED_FROM_TYPE,
    } <= {origin.value for origin in HistoryOrigin}


# Vinculos (D6).


def test_SetoresDoTipoGeramItemEmCadaPropriedadeEEmCadaSetorMudado() -> None:
    entries = property_type_sectors_entries(
        _context(),
        PropertyType.HOTEL,
        ["p-1", "p-2"],
        [RECEPCAO, COZINHA],
        [COZINHA, LAZER],
        {"s-1": [PropertyType.HEADQUARTERS, PropertyType.HOTEL], "s-3": []},
    )

    assert [(entry.target.value, entry.property_id or entry.sector_id) for entry in entries] == [
        ("property", "p-1"),
        ("property", "p-2"),
        ("sector", "s-1"),
        ("sector", "s-3"),
    ]
    assert _summary(entries) == [
        ("linksChanged", HistoryOrigin.PROPERTY_TYPE_SECTORS_CHANGED),
        ("linksChanged", HistoryOrigin.PROPERTY_TYPE_SECTORS_CHANGED),
        ("linksChanged", None),
        ("linksChanged", None),
    ]
    assert entries[0].changes == (
        FieldChange(
            "sectors", ["s-1", "s-2"], ["s-2", "s-3"], (RECEPCAO, COZINHA), (COZINHA, LAZER)
        ),
    )
    # Codigos de tipo, sem referencias.
    assert entries[2].changes == (
        FieldChange("propertyTypes", ["hotel", "headquarters"], ["headquarters"]),
    )
    assert entries[3].changes == (FieldChange("propertyTypes", [], ["hotel"]),)


def test_CargosDoSetorGeramItemNoSetorEEmCadaCargoMudado() -> None:
    sector, removed, added = sector_job_titles_entries(
        _context(),
        RECEPCAO,
        [GERENTE, AUXILIAR],
        [GERENTE, CHEFE],
        {"c-2": [RECEPCAO, LAZER], "c-3": [COZINHA]},
    )

    assert sector.sector_id == "s-1"
    assert sector.changes == (
        FieldChange(
            "jobTitles", ["c-1", "c-2"], ["c-1", "c-3"], (GERENTE, AUXILIAR), (GERENTE, CHEFE)
        ),
    )
    assert removed.job_title_id == "c-2"
    assert removed.changes == (
        FieldChange("sectors", ["s-1", "s-3"], ["s-3"], (RECEPCAO, LAZER), (LAZER,)),
    )
    assert added.job_title_id == "c-3"
    assert added.changes == (
        FieldChange("sectors", ["s-2"], ["s-2", "s-1"], (COZINHA,), (COZINHA, RECEPCAO)),
    )
    assert _summary((sector, removed, added)) == [("linksChanged", None)] * 3


def test_SetorInativadoPerdeOsCargosComAOrigemEmTodosOsItens() -> None:
    entries = sector_job_titles_entries(
        _context(),
        RECEPCAO,
        [GERENTE, AUXILIAR],
        [],
        {"c-1": [RECEPCAO], "c-2": [RECEPCAO]},
        HistoryOrigin.SECTOR_INACTIVATED,
    )

    assert _summary(entries) == [("linksChanged", HistoryOrigin.SECTOR_INACTIVATED)] * 3


@pytest.mark.parametrize("current", [[RECEPCAO, COZINHA], [COZINHA, RECEPCAO]])
def test_MesmosVinculosNaoGeramItemNemEmOutraOrdem(current: list[HistoryReference]) -> None:
    previous = [RECEPCAO, COZINHA]

    assert (
        property_type_sectors_entries(
            _context(), PropertyType.HOTEL, ["p-1"], previous, current, {}
        )
        == ()
    )
    assert sector_job_titles_entries(_context(), LAZER, previous, current, {}) == ()


def test_CargoSuperiorGeraLinksChangedComAReferencia() -> None:
    [moved] = job_title_parent_entries(
        _context(), "c-2", CHEFE, GERENTE, HistoryOrigin.PARENT_JOB_TITLE_DELETED
    )
    [to_top] = job_title_parent_entries(_context(), "c-2", GERENTE, None)

    assert (moved.target, moved.job_title_id) == (HistoryTarget.JOB_TITLE, "c-2")
    assert _summary((moved, to_top)) == [
        ("linksChanged", HistoryOrigin.PARENT_JOB_TITLE_DELETED),
        ("linksChanged", None),
    ]
    assert moved.changes == (
        FieldChange("parentJobTitleId", "c-3", "c-1", (CHEFE,), (GERENTE,)),
    )
    assert to_top.changes == (FieldChange("parentJobTitleId", "c-1", None, (GERENTE,), ()),)


def test_MesmoCargoSuperiorNaoGeraItem() -> None:
    assert job_title_parent_entries(_context(), "c-2", GERENTE, GERENTE) == ()
    assert job_title_parent_entries(_context(), "c-2", None, None) == ()


# Formato gravado (data-model.md, "Item de `changes`").


def test_CampoDeReferenciaVaiEVoltaNoFormatoDoContrato() -> None:
    change = FieldChange(
        "managers", ["user-021"], [], (HistoryReference("user-021", "Paulo Lima"),), ()
    )

    assert change.to_dict() == {
        "field": "managers",
        "previousValue": ["user-021"],
        "newValue": [],
        "previousReferences": [{"id": "user-021", "name": "Paulo Lima"}],
        "newReferences": [],
    }
    assert FieldChange.from_dict(change.to_dict()) == change


def test_ResponsaveisLevamOPrincipalNoFormatoDoContrato() -> None:
    change = FieldChange(
        "managers",
        [],
        ["user-1", "user-2"],
        (),
        (HistoryReference("user-1", "Ana"), HistoryReference("user-2", "Bia")),
        PrimaryManagers(None, None),
    )

    data = change.to_dict()

    assert (data["previousPrimaryId"], data["newPrimaryId"]) == (None, None)
    assert FieldChange.from_dict(data) == change


def test_ItemGravadoAntesDoPrincipalVoltaSemEle() -> None:
    data = {
        "field": "managers",
        "previousValue": [],
        "newValue": ["user-1"],
        "previousReferences": [],
        "newReferences": [{"id": "user-1", "name": "Ana"}],
    }

    assert FieldChange.from_dict(data).primary is None
    assert FieldChange.from_dict(data).to_dict() == data


def test_CampoSimplesNaoTrazReferencias() -> None:
    change = FieldChange("name", "a", "b")

    assert change.to_dict() == {"field": "name", "previousValue": "a", "newValue": "b"}
    assert FieldChange.from_dict(change.to_dict()) == change
