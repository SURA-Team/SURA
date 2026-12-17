"""Perfil exibido: montagem, cache em memoria e degradacao (T028; pesquisa R4)."""

from __future__ import annotations

import threading
from collections.abc import Sequence
from dataclasses import asdict

import pytest

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.ports.directory import (
    DirectoryEntry,
    DirectoryPage,
    StructureRef,
)
from chat_api.application.profile_resolver import (
    PHOTO_URL_CACHE_SECONDS,
    PROFILE_CACHE_SECONDS,
    ChatProfile,
    FreshUserLookup,
    NamedRef,
    ProfileResolver,
)

ANA = DirectoryEntry(
    id="u-1",
    status="active",
    name="Ana Souza",
    photo_file_id="file-1",
    property_id="p-1",
    job_title_id="j-1",
)
BRUNO = DirectoryEntry(id="u-2", status="inactive", name="Bruno Costa")
CARLA = DirectoryEntry(id="u-3", status="blocked", name="Carla Dias", property_id="p-2")


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class FakeUsers:
    def __init__(self, entries: Sequence[DirectoryEntry]) -> None:
        self.entries = {entry.id: entry for entry in entries}
        self.calls: list[list[str]] = []
        self.down = False

    def list_active(self, **kwargs: object) -> DirectoryPage:  # pragma: no cover - nao usado
        raise NotImplementedError

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        self.calls.append(list(ids))
        if self.down:
            raise DependencyUnavailableError("users-api")
        return [self.entries[i] for i in ids if i in self.entries]


class FakeStructure:
    def __init__(self) -> None:
        self.properties = {
            "p-1": StructureRef("p-1", "Hotel Centro", "active"),
            "p-2": StructureRef("p-2", "Hotel Praia", "inactive"),
        }
        self.job_titles = {"j-1": StructureRef("j-1", "Recepcionista", "active")}
        self.calls: list[tuple[str, list[str]]] = []
        self.down = False

    def lookup_properties(self, ids: Sequence[str], correlation_id: str | None) -> list[StructureRef]:
        return self._lookup("properties", self.properties, ids)

    def lookup_job_titles(self, ids: Sequence[str], correlation_id: str | None) -> list[StructureRef]:
        return self._lookup("job_titles", self.job_titles, ids)

    def _lookup(
        self, kind: str, source: dict[str, StructureRef], ids: Sequence[str]
    ) -> list[StructureRef]:
        self.calls.append((kind, list(ids)))
        if self.down:
            raise DependencyUnavailableError("org-api")
        return [source[i] for i in ids if i in source]


class FakeFiles:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None]] = []
        self.down = False

    def issue_read_url(
        self, file_id: str, access_token: str | None, correlation_id: str | None
    ) -> str | None:
        self.calls.append((file_id, access_token))
        if self.down:
            raise DependencyUnavailableError("files-api")
        return f"https://s3.local/{file_id}?assinatura=x"


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def deps() -> tuple[FakeUsers, FakeStructure, FakeFiles]:
    return FakeUsers([ANA, BRUNO, CARLA]), FakeStructure(), FakeFiles()


def _resolver(deps: tuple[FakeUsers, FakeStructure, FakeFiles], clock: Clock) -> ProfileResolver:
    users, structure, files = deps
    return ProfileResolver(users=users, structure=structure, files=files, clock=clock)


def test_perfil_completo_so_com_nome_foto_cargo_e_propriedade(deps, clock) -> None:
    profiles = _resolver(deps, clock).resolve(["u-1"], access_token="tok", correlation_id="c")

    assert profiles == {
        "u-1": ChatProfile(
            id="u-1",
            name="Ana Souza",
            status="active",
            photo_url="https://s3.local/file-1?assinatura=x",
            job_title=NamedRef("j-1", "Recepcionista"),
            property=NamedRef("p-1", "Hotel Centro"),
        )
    }
    # Nenhum campo de contato existe no perfil (FR-003, SC-003).
    # `contact_restricted` e da SPEC-023 e so vale no diretorio.
    assert set(asdict(profiles["u-1"])) == {
        "id", "name", "status", "photo_url", "job_title", "property", "contact_restricted"
    }


def test_situacao_diferente_de_active_vira_inactive(deps, clock) -> None:
    profiles = _resolver(deps, clock).resolve(["u-2", "u-3"], access_token=None, correlation_id=None)
    assert profiles["u-2"].status == "inactive"
    assert profiles["u-3"].status == "inactive"


def test_identificador_sem_usuario_nao_volta(deps, clock) -> None:
    profiles = _resolver(deps, clock).resolve(
        ["u-1", "nao-existe", "u-1"], access_token=None, correlation_id=None
    )
    assert list(profiles) == ["u-1"]
    users, _, _ = deps
    assert users.calls == [["u-1", "nao-existe"]]


def test_cache_de_perfis_e_nomes_vale_60_segundos(deps, clock) -> None:
    resolver = _resolver(deps, clock)
    users, structure, _ = deps

    resolver.resolve(["u-1"], access_token=None, correlation_id=None)
    clock.now += PROFILE_CACHE_SECONDS - 1
    resolver.resolve(["u-1"], access_token=None, correlation_id=None)
    assert len(users.calls) == 1
    assert len(structure.calls) == 2  # propriedades e cargos, uma vez cada

    clock.now += 2
    resolver.resolve(["u-1"], access_token=None, correlation_id=None)
    assert len(users.calls) == 2
    assert len(structure.calls) == 4


def test_cache_da_url_da_foto_vale_10_minutos(deps, clock) -> None:
    resolver = _resolver(deps, clock)
    _, _, files = deps

    resolver.resolve(["u-1"], access_token="tok", correlation_id=None)
    clock.now += PROFILE_CACHE_SECONDS + 1
    resolver.resolve(["u-1"], access_token="tok", correlation_id=None)
    assert len(files.calls) == 1

    clock.now += PHOTO_URL_CACHE_SECONDS
    resolver.resolve(["u-1"], access_token="tok", correlation_id=None)
    assert len(files.calls) == 2
    assert files.calls[0] == ("file-1", "tok")


def test_sem_usuarios_a_consulta_fica_indisponivel(deps, clock) -> None:
    users, _, _ = deps
    users.down = True
    with pytest.raises(DependencyUnavailableError):
        _resolver(deps, clock).resolve(["u-1"], access_token=None, correlation_id=None)


def test_sem_estrutura_o_perfil_sai_sem_cargo_e_propriedade(deps, clock) -> None:
    _, structure, _ = deps
    structure.down = True
    profile = _resolver(deps, clock).resolve(["u-1"], access_token=None, correlation_id=None)["u-1"]
    assert profile.job_title is None and profile.property is None
    assert profile.photo_url is not None


def test_sem_arquivos_o_perfil_sai_sem_foto(deps, clock) -> None:
    _, _, files = deps
    files.down = True
    profile = _resolver(deps, clock).resolve(["u-1"], access_token=None, correlation_id=None)["u-1"]
    assert profile.photo_url is None
    assert profile.property == NamedRef("p-1", "Hotel Centro")


def test_nomes_de_propriedade_em_qualquer_situacao(deps, clock) -> None:
    refs = _resolver(deps, clock).properties(["p-2", "p-x"], correlation_id=None)
    assert refs == {"p-2": StructureRef("p-2", "Hotel Praia", "inactive")}


def test_itens_da_lista_entram_no_cache(deps, clock) -> None:
    resolver = _resolver(deps, clock)
    users, _, _ = deps
    resolver.remember([ANA])
    resolver.directory_entries(["u-1"], correlation_id=None)
    assert users.calls == []


def test_usuario_sem_nome_sai_com_nome_vazio(clock) -> None:
    pending = DirectoryEntry(id="u-9", status="pendingRegistration")
    deps = (FakeUsers([pending]), FakeStructure(), FakeFiles())
    profile = _resolver(deps, clock).resolve(["u-9"], access_token=None, correlation_id=None)["u-9"]
    assert profile.name == "" and profile.status == "inactive"


def test_snapshot_guarda_o_momento_da_leitura(deps, clock) -> None:
    from datetime import UTC, datetime, timedelta

    moments = iter([datetime(2026, 12, 1, tzinfo=UTC), datetime(2026, 12, 2, tzinfo=UTC)])
    users, structure, files = deps
    resolver = ProfileResolver(
        users=users, structure=structure, files=files, clock=clock,
        wall_clock=lambda: next(moments),
    )

    _, first = resolver.directory_snapshots(["u-1"], None)["u-1"]
    clock.now += 10
    _, cached = resolver.directory_snapshots(["u-1"], None)["u-1"]
    clock.now += PROFILE_CACHE_SECONDS
    _, fresh = resolver.directory_snapshots(["u-1"], None)["u-1"]

    assert first == cached == datetime(2026, 12, 1, tzinfo=UTC)
    assert fresh == first + timedelta(days=1)


def test_urls_das_fotos_que_faltam_sao_pedidas_em_paralelo(clock) -> None:
    """`issueFileReadUrl` recebe um arquivo por chamada: as fotos nao esperam uma a outra."""

    entries = [
        DirectoryEntry(id=f"u-{n}", status="active", name=f"Pessoa {n}", photo_file_id=f"file-{n}")
        for n in range(1, 4)
    ]
    # So passa quando as tres chamadas estao em andamento ao mesmo tempo.
    juntas = threading.Barrier(3, timeout=5)

    class FilesSimultaneos(FakeFiles):
        def issue_read_url(
            self, file_id: str, access_token: str | None, correlation_id: str | None
        ) -> str | None:
            juntas.wait()
            return super().issue_read_url(file_id, access_token, correlation_id)

    files = FilesSimultaneos()
    resolver = ProfileResolver(
        users=FakeUsers(entries), structure=FakeStructure(), files=files, clock=clock
    )

    profiles = resolver.resolve(["u-1", "u-2", "u-3"], access_token="tok", correlation_id=None)

    assert {p.id: p.photo_url for p in profiles.values()} == {
        f"u-{n}": f"https://s3.local/file-{n}?assinatura=x" for n in range(1, 4)
    }
    assert sorted(files.calls) == [(f"file-{n}", "tok") for n in range(1, 4)]


def test_consulta_fresca_vai_sempre_a_usuarios_e_alimenta_o_cache(deps, clock) -> None:
    """A criacao confere quem esta ativo agora; a conversa criada sai do cache (#159)."""

    users, _, _ = deps
    resolver = _resolver(deps, clock)
    resolver.remember([ANA])
    fresh = FreshUserLookup(users, resolver)

    assert fresh.lookup(["u-1"], None) == [ANA]
    assert users.calls == [["u-1"]]

    users.down = True
    profile = resolver.resolve(["u-1"], access_token=None, correlation_id=None)["u-1"]
    assert profile.name == "Ana Souza"
    assert users.calls == [["u-1"]]


# Permissoes do perfil restrito no cache e consulta sem cache (SPEC-023, T019; R3).

RESTRITA = DirectoryEntry(
    id="u-9", status="active", name="Rita RH", chat_permissions=("chat.restrictedProfile.apply",)
)


def _permission_resolver(users: FakeUsers, clock: Clock) -> ProfileResolver:
    return ProfileResolver(users, FakeStructure(), FakeFiles(), clock=clock)


def test_chat_permissions_vem_do_cache_de_perfis() -> None:
    users, clock = FakeUsers([RESTRITA, ANA]), Clock()
    resolver = _permission_resolver(users, clock)

    first = resolver.chat_permissions(["u-9", "u-1"], "corr")
    users.entries["u-9"] = DirectoryEntry(id="u-9", status="active", name="Rita RH")
    second = resolver.chat_permissions(["u-9"], "corr")

    assert first["u-9"].restricted is True
    assert first["u-1"].restricted is False
    # Dentro dos 60 segundos, a tela ainda ve a regra antiga.
    assert second["u-9"].restricted is True
    assert users.calls == [["u-9", "u-1"]]


def test_consulta_sem_cache_vai_sempre_ao_servico_de_usuarios() -> None:
    users, clock = FakeUsers([RESTRITA]), Clock()
    resolver = _permission_resolver(users, clock)

    resolver.chat_permissions(["u-9"], "corr")
    users.entries["u-9"] = DirectoryEntry(id="u-9", status="active", name="Rita RH")
    fresh = resolver.fresh_directory_entries(["u-9", "u-9"], "corr")

    # A permissao retirada vale na requisicao seguinte (FR-013).
    assert fresh["u-9"].chat_permissions == ()
    assert users.calls == [["u-9"], ["u-9"]]
    # E a resposta nova fica no cache para as telas.
    assert resolver.chat_permissions(["u-9"], "corr")["u-9"].restricted is False
    assert len(users.calls) == 2
