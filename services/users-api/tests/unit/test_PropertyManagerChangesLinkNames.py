"""Cargo e propriedade de quem fica no 409 do principal (SPEC-013, T084; research D10).

O vinculo vem da base do Servico de Usuarios; os nomes, de `lookupPropertiesByIds` e
`lookupJobTitlesByIds` do org-api, numa chamada de cada, so no caminho do 409. Se elas
falharem, os campos ficam de fora e o 409 segue.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import pytest

from users_api.application.ports.property_managers import (
    LastPropertyManagerError,
    PrimaryPropertyManagerError,
)
from users_api.application.ports.structure_names import StructureNamesUnavailableError
from users_api.application.property_manager_changes import PropertyManagerChanges
from users_api.domain.property_managers import (
    ManagerChangeKind,
    PrimaryManagerBlock,
    PropertyManagerChange,
    PropertyManagerChangeResult,
    RemainingManager,
)

CHANGE = PropertyManagerChange(
    user_id="user-1", kind=ManagerChangeKind.INACTIVATION, requested_by="admin"
)


@dataclass
class FakePort:
    error: Exception | None = None

    def check(self, change, correlation_id):  # type: ignore[no-untyped-def]
        if self.error is not None:
            raise self.error
        return PropertyManagerChangeResult()

    def apply(self, operation_id, change, correlation_id):  # type: ignore[no-untyped-def]
        return self.check(change, correlation_id)


@dataclass
class FakeUsers:
    names: dict[str, str | None] = field(default_factory=dict)
    links: dict[str, tuple[str, str]] = field(default_factory=dict)
    links_requested: list[list[str]] = field(default_factory=list)

    def names_by_ids(self, user_ids: Sequence[str]) -> dict[str, str | None]:
        return {user_id: self.names[user_id] for user_id in user_ids if user_id in self.names}

    def official_links_by_ids(self, user_ids: Sequence[str]) -> dict[str, tuple[str, str]]:
        self.links_requested.append(list(user_ids))
        return {user_id: self.links[user_id] for user_id in user_ids if user_id in self.links}


@dataclass
class FakeStructureNames:
    properties: dict[str, str] = field(default_factory=dict)
    job_titles: dict[str, str] = field(default_factory=dict)
    properties_available: bool = True
    job_titles_available: bool = True
    calls: list[tuple[str, list[str], str | None]] = field(default_factory=list)

    def property_names(self, property_ids, correlation_id):  # type: ignore[no-untyped-def]
        self.calls.append(("properties", list(property_ids), correlation_id))
        if not self.properties_available:
            raise StructureNamesUnavailableError
        return {item: self.properties[item] for item in property_ids if item in self.properties}

    def job_title_names(self, job_title_ids, correlation_id):  # type: ignore[no-untyped-def]
        self.calls.append(("jobTitles", list(job_title_ids), correlation_id))
        if not self.job_titles_available:
            raise StructureNamesUnavailableError
        return {item: self.job_titles[item] for item in job_title_ids if item in self.job_titles}


def _blocked() -> PrimaryPropertyManagerError:
    return PrimaryPropertyManagerError(
        (
            PrimaryManagerBlock(
                "property-1",
                "Hotel Lapa",
                (RemainingManager("user-14"), RemainingManager("user-15")),
            ),
            PrimaryManagerBlock("property-3", "Hotel Batel", (RemainingManager("user-14"),)),
        )
    )


def _users() -> FakeUsers:
    return FakeUsers(
        names={"user-14": "Bruna Souza", "user-15": None},
        links={"user-14": ("property-2", "jt-recep")},
    )


def _names(**overrides: object) -> FakeStructureNames:
    names = FakeStructureNames(
        properties={"property-2": "Hotel Centro"}, job_titles={"jt-recep": "Recepcionista"}
    )
    for key, value in overrides.items():
        setattr(names, key, value)
    return names


def _remaining(changes: PropertyManagerChanges) -> list[tuple[RemainingManager, ...]]:
    with pytest.raises(PrimaryPropertyManagerError) as raised:
        changes.check(CHANGE, "corr-1")
    return [block.remaining_managers for block in raised.value.properties]


def test_QuemTemVinculoGanhaCargoEPropriedadeNumaChamadaDeCada() -> None:
    names = _names()
    changes = PropertyManagerChanges(FakePort(_blocked()), _users(), names)

    remaining = _remaining(changes)

    bruna = RemainingManager("user-14", "Bruna Souza", "Recepcionista", "Hotel Centro")
    assert remaining == [(bruna, RemainingManager("user-15")), (bruna,)]
    assert names.calls == [
        ("properties", ["property-2"], "corr-1"),
        ("jobTitles", ["jt-recep"], "corr-1"),
    ]


def test_ConsultaDePropriedadesForaDoArDeixaSoOCargo() -> None:
    changes = PropertyManagerChanges(
        FakePort(_blocked()), _users(), _names(properties_available=False)
    )

    [first, _] = _remaining(changes)

    assert first[0] == RemainingManager("user-14", "Bruna Souza", "Recepcionista", None)


def test_ConsultaDeCargosForaDoArDeixaSoAPropriedade() -> None:
    changes = PropertyManagerChanges(
        FakePort(_blocked()), _users(), _names(job_titles_available=False)
    )

    [first, _] = _remaining(changes)

    assert first[0] == RemainingManager("user-14", "Bruna Souza", None, "Hotel Centro")


def test_SemVinculoNaoConsultaOOrgApi() -> None:
    names = _names()
    changes = PropertyManagerChanges(FakePort(_blocked()), FakeUsers(names={"user-14": "Bruna"}), names)

    [first, _] = _remaining(changes)

    assert first[0] == RemainingManager("user-14", "Bruna")
    assert names.calls == []


def test_SemOClienteDeNomesFicaSoONome() -> None:
    users = _users()
    changes = PropertyManagerChanges(FakePort(_blocked()), users)

    [first, _] = _remaining(changes)

    assert first[0] == RemainingManager("user-14", "Bruna Souza")
    assert users.links_requested == []


def test_SemBloqueioNadaEConsultado() -> None:
    users, names = _users(), _names()
    changes = PropertyManagerChanges(FakePort(), users, names)

    changes.apply("op-1", CHANGE, "corr-1")

    assert users.links_requested == []
    assert names.calls == []


def test_UltimoResponsavelPassaSemMudar() -> None:
    error = LastPropertyManagerError(("property-1",))
    changes = PropertyManagerChanges(FakePort(error), _users(), _names())

    with pytest.raises(LastPropertyManagerError) as raised:
        changes.check(CHANGE, "corr-1")

    assert raised.value is error
