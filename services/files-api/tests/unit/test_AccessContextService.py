"""Contexto de acesso (SPEC-002, T012; pesquisa R1; ADR-054, item 8)."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

from access_fakes import FakeOrganization, FakeUsers, ImmediateExecutor

from files_api.application.access_context_service import AccessContextService
from files_api.application.ports.organization_directory import ManagedUnits
from files_api.application.ports.user_access_directory import OfficialLink
from files_api.domain.permissions import (
    FILES_FOLDERS_READ_ALL,
    FILES_READ,
    GrantedPermission,
    Principal,
)

READER = Principal("u-1", (GrantedPermission(FILES_READ),))
DIRECTOR = Principal("u-dir", (GrantedPermission(FILES_READ), GrantedPermission(FILES_FOLDERS_READ_ALL)))


def _service(users: FakeUsers, org: FakeOrganization) -> AccessContextService:
    return AccessContextService(users, org, executor=ImmediateExecutor())  # type: ignore[arg-type]


def test_MontaOContextoComPerfisVinculoEResponsabilidades() -> None:
    users = FakeUsers(
        roles={"u-1": frozenset({"auditoria"})},
        links={"u-1": OfficialLink("p-sede", "s-fin")},
    )
    org = FakeOrganization(
        managed={"u-1": ManagedUnits(property_sectors=frozenset({("p-sede", "s-fin")}))}
    )

    context = _service(users, org).build(READER, "corr")

    assert context.roles == frozenset({"auditoria"})
    assert (context.official_property_id, context.official_sector_id) == ("p-sede", "s-fin")
    assert context.managed_property_sectors == frozenset({("p-sede", "s-fin")})
    assert context.fully_known


def test_AsTresConsultasCorremEmParalelo() -> None:
    barrier = threading.Barrier(3, timeout=5)

    class Waiting(FakeUsers):
        def get_roles(self, user_id, correlation_id):
            barrier.wait()
            return super().get_roles(user_id, correlation_id)

        def get_official_link(self, user_id, correlation_id):
            barrier.wait()
            return super().get_official_link(user_id, correlation_id)

    class WaitingOrg(FakeOrganization):
        def get_managed_units(self, user_id, correlation_id):
            barrier.wait()
            return super().get_managed_units(user_id, correlation_id)

    service = AccessContextService(Waiting(), WaitingOrg(), executor=ThreadPoolExecutor(3))

    # Em serie, a barreira de 3 nunca abriria e o teste estouraria o tempo.
    assert service.build(READER, None).fully_known


def test_DiretoriaNaoConsultaNadaParaLer() -> None:
    users, org = FakeUsers(), FakeOrganization()

    context = _service(users, org).build(DIRECTOR, None)

    assert context.has_read_all
    assert users.calls == [] and org.calls == []


def test_DiretoriaConsultaParaGerir() -> None:
    users, org = FakeUsers(), FakeOrganization()

    _service(users, org).build(DIRECTOR, None, for_management=True)

    assert org.calls == ["managed:u-dir"]


def test_DuasConsultasSeguidasConsultamDuasVezesSemCache() -> None:
    users, org = FakeUsers(), FakeOrganization()
    service = _service(users, org)

    service.build(READER, None)
    service.build(READER, None)

    assert users.calls.count("roles:u-1") == 2
    assert org.calls.count("managed:u-1") == 2


def test_FonteForaDoArFicaDesconhecidaSemDerrubarAsOutras() -> None:
    users = FakeUsers(down=True)
    org = FakeOrganization(managed={"u-1": ManagedUnits(properties=frozenset({"p-hotel"}))})

    context = _service(users, org).build(READER, None)

    assert not context.roles_known and not context.link_known
    assert context.managers_known
    assert context.managed_properties == frozenset({"p-hotel"})

    org_down = _service(FakeUsers(), FakeOrganization(down=True)).build(READER, None)
    assert not org_down.managers_known and org_down.roles_known


def test_SemUsuarioNoTokenNaoConsulta() -> None:
    users, org = FakeUsers(), FakeOrganization()

    context = _service(users, org).build(Principal(None, READER.permissions), None)

    assert context.user_id is None
    assert users.calls == [] and org.calls == []
