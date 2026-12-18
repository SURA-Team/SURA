"""Nome do cargo e da propriedade do vinculo oficial (SPEC-013, research D10).

Estrutura Organizacional troca o `propertyId` e o `jobTitleId` que o Servico de Usuarios
devolve pelos nomes do proprio banco, numa leitura em lote de cada.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import SimpleNamespace

from property_fixtures import ADMIN, FakeUserLookup, build_context, property_data

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.official_link_names import (
    OfficialLinkNameResolver,
    OfficialLinkNames,
)
from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus

NOW = datetime(2026, 12, 9, tzinfo=UTC)


def _job_title(job_title_id: str, name: str) -> JobTitle:
    return JobTitle(
        job_title_id=job_title_id,
        code=f"CAR-{job_title_id}",
        data=JobTitleData(name=name),
        status=JobTitleStatus.ACTIVE,
        created_at=NOW,
        updated_at=NOW,
    )


@dataclass
class CountingProperties:
    found: dict[str, str]
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def get_by_ids(self, property_ids: tuple[str, ...]) -> dict[str, SimpleNamespace]:
        # O resolvedor so le `data.name`.
        self.calls.append(property_ids)
        return {
            property_id: SimpleNamespace(data=SimpleNamespace(name=name))
            for property_id, name in self.found.items()
            if property_id in property_ids
        }


@dataclass
class CountingJobTitles:
    found: dict[str, str]
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def get_by_ids(self, job_title_ids: tuple[str, ...]) -> dict[str, JobTitle]:
        self.calls.append(job_title_ids)
        return {
            job_title_id: _job_title(job_title_id, name)
            for job_title_id, name in self.found.items()
            if job_title_id in job_title_ids
        }


def _resolver(
    properties: dict[str, str] | None = None, job_titles: dict[str, str] | None = None
) -> tuple[OfficialLinkNameResolver, CountingProperties, CountingJobTitles]:
    props = CountingProperties(properties or {"property-batel": "Hotel Batel"})
    jobs = CountingJobTitles(job_titles or {"jt-gerente": "Gerente de Hospedagem"})
    return OfficialLinkNameResolver(props, jobs), props, jobs  # type: ignore[arg-type]


def test_TrocaOsIdentificadoresPelosNomes() -> None:
    resolver, _, _ = _resolver()

    names = resolver.resolve({"user-10": ("property-batel", "jt-gerente")})

    assert names == {
        "user-10": OfficialLinkNames(
            job_title_name="Gerente de Hospedagem", link_property_name="Hotel Batel"
        )
    }


def test_SemVinculoFicaDeFora() -> None:
    resolver, props, jobs = _resolver()

    assert resolver.resolve({"user-10": (None, None)}) == {}
    assert props.calls == jobs.calls == []


def test_CargoInexistenteSaiSoComAPropriedade() -> None:
    resolver, _, _ = _resolver()

    names = resolver.resolve({"user-10": ("property-batel", "jt-apagado")})

    assert names == {"user-10": OfficialLinkNames(link_property_name="Hotel Batel")}


def test_PropriedadeInexistenteSaiSoComOCargo() -> None:
    resolver, _, _ = _resolver()

    names = resolver.resolve({"user-10": ("property-apagada", "jt-gerente")})

    assert names == {"user-10": OfficialLinkNames(job_title_name="Gerente de Hospedagem")}


def test_CargoEPropriedadeInexistentesFicamDeFora() -> None:
    resolver, _, _ = _resolver()

    assert resolver.resolve({"user-10": ("property-apagada", "jt-apagado")}) == {}


def test_UmaLeituraDeCadaParaTodosOsUsuariosSemRepetir() -> None:
    resolver, props, jobs = _resolver()

    resolver.resolve(
        {
            "user-10": ("property-batel", "jt-gerente"),
            "user-20": ("property-batel", "jt-gerente"),
            "user-30": ("property-batel", None),
        }
    )

    assert props.calls == [("property-batel",)]
    assert jobs.calls == [("jt-gerente",)]


def test_SemRepositorioDeCargosSaiSoComAPropriedade() -> None:
    props = CountingProperties({"property-batel": "Hotel Batel"})
    resolver = OfficialLinkNameResolver(props, None)  # type: ignore[arg-type]

    names = resolver.resolve({"user-10": ("property-batel", "jt-gerente")})

    assert names == {"user-10": OfficialLinkNames(link_property_name="Hotel Batel")}


# No servico de propriedades: o Servico de Usuarios sem resposta tira os tres campos.


def _service_with_link(available: bool = True):  # type: ignore[no-untyped-def]
    lookup = FakeUserLookup()
    ctx = build_context(user_lookup=lookup)
    ctx.job_titles.save(_job_title("jt-gerente", "Gerente de Hospedagem"), NO_HISTORY)
    batel = ctx.service.create(
        ADMIN, property_data(name="Hotel Batel", document="11222333000181")
    )
    lookup.links = {"user-10": (batel.property.property_id, "jt-gerente")}
    created = ctx.service.create(ADMIN, property_data())
    lookup.available = available
    return ctx, created.property.property_id


def test_DetalheTrazCargoEPropriedadeDoResponsavel() -> None:
    ctx, property_id = _service_with_link()

    view = ctx.service.get(ADMIN, property_id)

    assert view.manager_links == {
        "user-10": OfficialLinkNames(
            job_title_name="Gerente de Hospedagem", link_property_name="Hotel Batel"
        )
    }


def test_UsuariosSemRespostaDetalheSaiSemCargoEPropriedade() -> None:
    ctx, property_id = _service_with_link(available=False)

    view = ctx.service.get(ADMIN, property_id)

    assert view.manager_names == {}
    assert view.manager_links == {}
