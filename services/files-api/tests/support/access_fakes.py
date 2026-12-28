"""Diretorios falsos de Usuarios e de Estrutura para os testes do acesso as pastas."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from files_api.application.ports.organization_directory import (
    DirectoryProperty,
    ManagedUnits,
    PropertyInfo,
)
from files_api.application.ports.user_access_directory import (
    DirectoryUnavailableError,
    OfficialLink,
    RoleEntry,
)


@dataclass
class FakeUsers:
    roles: dict[str, frozenset[str]] = field(default_factory=dict)
    links: dict[str, OfficialLink] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)
    role_directory: tuple[RoleEntry, ...] = ()
    down: bool = False
    calls: list[str] = field(default_factory=list)

    def _check(self, call: str) -> None:
        self.calls.append(call)
        if self.down:
            raise DirectoryUnavailableError("users-api")

    def get_roles(self, user_id: str, correlation_id: str | None) -> frozenset[str]:
        self._check(f"roles:{user_id}")
        return self.roles.get(user_id, frozenset())

    def get_official_link(self, user_id: str, correlation_id: str | None) -> OfficialLink | None:
        self._check(f"link:{user_id}")
        return self.links.get(user_id)

    def list_roles(self, correlation_id: str | None) -> tuple[RoleEntry, ...]:
        self._check("roleDirectory")
        return self.role_directory

    def lookup_users(self, user_ids: Iterable[str], correlation_id: str | None) -> dict[str, str]:
        self._check("lookup")
        return {user_id: self.names[user_id] for user_id in user_ids if user_id in self.names}


@dataclass
class FakeOrganization:
    managed: dict[str, ManagedUnits] = field(default_factory=dict)
    properties: dict[str, PropertyInfo] = field(default_factory=dict)
    directory: tuple[DirectoryProperty, ...] = ()
    unit_managers: dict[tuple[str, str | None], tuple[str, ...]] = field(default_factory=dict)
    down: bool = False
    calls: list[str] = field(default_factory=list)

    def _check(self, call: str) -> None:
        self.calls.append(call)
        if self.down:
            raise DirectoryUnavailableError("org-api")

    def get_managed_units(self, user_id: str, correlation_id: str | None) -> ManagedUnits:
        self._check(f"managed:{user_id}")
        return self.managed.get(user_id, ManagedUnits())

    def get_unit_managers(
        self, property_id: str, sector_id: str | None, correlation_id: str | None
    ) -> tuple[str, ...]:
        self._check(f"unitManagers:{property_id}:{sector_id}")
        return self.unit_managers.get((property_id, sector_id), ())

    def lookup_properties(
        self, property_ids: Iterable[str], correlation_id: str | None
    ) -> dict[str, PropertyInfo]:
        self._check("properties")
        return {pid: self.properties[pid] for pid in property_ids if pid in self.properties}

    def list_property_directory(self, correlation_id: str | None) -> tuple[DirectoryProperty, ...]:
        self._check("directory")
        return self.directory


class ImmediateExecutor:
    """Executor sincrono: o teste continua deterministico."""

    def submit(self, fn, *args, **kwargs):
        from concurrent.futures import Future

        future: Future = Future()
        try:
            future.set_result(fn(*args, **kwargs))
        except BaseException as error:  # noqa: BLE001
            future.set_exception(error)
        return future
