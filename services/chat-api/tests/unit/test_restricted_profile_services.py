"""Perfil restrito nos casos de uso, com dubles em memoria (SPEC-023, historia 2).

A abertura da conversa 1 pra 1 (T040) e o `contactRestricted` do diretorio (T043). Os
mesmos cenarios rodam contra o banco em `tests/integration/test_restricted_profile.py`.
"""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import contextmanager
from typing import Any

import pytest

from chat_api.application.direct_conversation_service import DirectConversationService
from chat_api.application.directory_queries import DirectoryQueries
from chat_api.application.errors import PermissionDeniedError
from chat_api.application.ports.directory import (
    DirectoryEntry,
    DirectoryPage,
    StructureRef,
)
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.domain.permissions import GrantedPermission, Principal

RESTRICTED = "chat.restrictedProfile.apply"
CONTACT = "chat.restrictedProfiles.contact"
ENTRIES = {
    "a": DirectoryEntry(id="a", status="active", name="Ana"),
    "rh": DirectoryEntry(id="rh", status="active", name="Rita", chat_permissions=(RESTRICTED,)),
}


class Users:
    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        return [ENTRIES[i] for i in ids if i in ENTRIES]

    def list_active(self, **kwargs: Any) -> DirectoryPage:
        items = tuple(ENTRIES.values())
        return DirectoryPage(items=items, page=1, page_size=20, total_items=2, total_pages=1)


class Structure:
    def lookup_properties(self, ids: Sequence[str], cid: str | None) -> list[StructureRef]:
        return []

    def lookup_job_titles(self, ids: Sequence[str], cid: str | None) -> list[StructureRef]:
        return []


class Files:
    def issue_read_url(self, file_id: str, token: str | None, cid: str | None) -> None:
        return None


def _principal(user_id: str, *codes: str) -> Principal:
    return Principal(user_id=user_id, permissions=tuple(GrantedPermission(c) for c in codes))


def _direct_service() -> tuple[DirectConversationService, list[str]]:
    writes: list[str] = []

    class Conversations:
        def get_direct(self, key: str) -> None:
            return None

        def create_direct(self, *args: Any) -> Any:
            writes.append("create_direct")
            raise AssertionError("nao deveria criar")

    repos = type("Repos", (), {"conversations": Conversations()})()

    @contextmanager
    def unit_of_work():  # type: ignore[no-untyped-def]
        yield repos

    return DirectConversationService(unit_of_work, Users(), queries=None), writes  # type: ignore[arg-type]


def test_abrir_com_restrita_sem_a_permissao_e_403_sem_criar() -> None:
    service, writes = _direct_service()

    with pytest.raises(PermissionDeniedError) as caught:
        service.open(_principal("a"), "rh", access_token=None, correlation_id=None)

    assert caught.value.required_permission == CONTACT
    assert writes == []


def test_permissao_so_com_escopo_nao_libera() -> None:
    service, _ = _direct_service()
    principal = Principal(
        user_id="a", permissions=(GrantedPermission(CONTACT, scope="property"),)
    )

    with pytest.raises(PermissionDeniedError):
        service.open(principal, "rh", access_token=None, correlation_id=None)


def _search(*codes: str) -> dict[str, bool | None]:
    users = Users()
    queries = DirectoryQueries(users, ProfileResolver(users, Structure(), Files()))
    page = queries.search(
        _principal("eu", *codes),
        search=None,
        page=1,
        page_size=20,
        access_token=None,
        correlation_id=None,
    )
    return {item.id: item.contact_restricted for item in page.items}


def test_diretorio_marca_contact_restricted_so_sem_a_permissao() -> None:
    assert _search() == {"a": False, "rh": True}
    assert _search(CONTACT) == {"a": False, "rh": False}
