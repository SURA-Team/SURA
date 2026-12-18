"""Perfil exibido (`ChatProfile`), montado na consulta (pesquisa da SPEC-022, R4).

O Chat mostra de cada colega so nome, foto, cargo e propriedade, nunca e-mail, telefone,
CPF ou endereco (FR-003, SC-003). Nada disso e guardado no banco: vem de Usuarios,
Estrutura Organizacional e Arquivos, em lote de ate 100 identificadores por chamada.

Cache em memoria, por processo: 60 segundos para perfis e nomes e 10 minutos para a URL
da foto, que vale 15 (ADR-015).

Indisponibilidade:
- sem Usuarios, `DependencyUnavailableError` (HTTP 503): nao ha o que mostrar;
- sem Estrutura Organizacional ou sem Arquivos, o perfil volta sem cargo, propriedade ou
  foto.

As URLs das fotos que faltam no cache sao pedidas em paralelo, porque `issueFileReadUrl`
recebe um arquivo por chamada (contrato de Arquivos).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.ports.directory import (
    DirectoryEntry,
    DirectoryPage,
    FileReadUrls,
    StructureLookup,
    StructureRef,
    UserDirectory,
)
from chat_api.domain.restricted_profile import ChatPermissionFlags

PROFILE_CACHE_SECONDS = 60.0
NAME_CACHE_SECONDS = 60.0
PHOTO_URL_CACHE_SECONDS = 600.0
# Chamadas simultaneas a Arquivos por consulta: a pagina de participantes tem ate 100.
PHOTO_URL_WORKERS = 8
ACTIVE = "active"
INACTIVE = "inactive"

@dataclass(frozen=True, slots=True)
class NamedRef:
    id: str
    name: str


@dataclass(frozen=True, slots=True)
class ChatProfile:
    """`ChatProfile` do contrato de Chat. `status` e so `active` ou `inactive`."""

    id: str
    name: str
    status: str
    photo_url: str | None = None
    job_title: NamedRef | None = None
    property: NamedRef | None = None
    # So em `searchChatDirectory` (SPEC-023, R9); None nos demais lugares.
    contact_restricted: bool | None = None


class TtlCache[K, V]:
    """Cache simples com validade por item, seguro entre threads."""

    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl_seconds
        self._clock = clock
        self._items: dict[K, tuple[float, V]] = {}
        self._lock = Lock()

    def get_many(self, keys: Iterable[K]) -> dict[K, V]:
        now = self._clock()
        found: dict[K, V] = {}
        with self._lock:
            for key in keys:
                item = self._items.get(key)
                if item is None:
                    continue
                expires_at, value = item
                if expires_at <= now:
                    del self._items[key]
                    continue
                found[key] = value
        return found

    def put(self, key: K, value: V) -> None:
        with self._lock:
            self._items[key] = (self._clock() + self._ttl, value)


class FreshUserLookup:
    """`UserDirectory` para as regras de quem esta ativo agora, sem o cache dos perfis.

    Consulta o Servico de Usuarios a cada chamada e guarda a resposta no cache dos
    perfis. A criacao do grupo, do canal e da conversa 1 pra 1 confere os colaboradores
    antes de gravar; com a resposta guardada, a conversa criada e montada sem nova
    consulta. Assim, o Servico de Usuarios fora do ar depois da gravacao nao vira 503 de
    uma criacao ja feita, que a nova tentativa repetiria (revisao do PR SURA#159).
    """

    def __init__(self, users: UserDirectory, profiles: ProfileResolver) -> None:
        self._users = users
        self._profiles = profiles

    def list_active(
        self,
        *,
        search: str | None,
        page: int,
        page_size: int,
        correlation_id: str | None,
        exclude_chat_permission: str | None = None,
    ) -> DirectoryPage:
        return self._users.list_active(
            search=search,
            page=page,
            page_size=page_size,
            correlation_id=correlation_id,
            exclude_chat_permission=exclude_chat_permission,
        )

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        entries = self._users.lookup(ids, correlation_id)
        self._profiles.remember(entries)
        return entries


def profile_status(user_status: str) -> str:
    """Qualquer situacao diferente de `active` aparece como `inactive` (DEC-007 q2)."""

    return ACTIVE if user_status == ACTIVE else INACTIVE


class ProfileResolver:
    """Monta `ChatProfile` em lote e resolve nomes de propriedades e cargos."""

    def __init__(
        self,
        users: UserDirectory,
        structure: StructureLookup,
        files: FileReadUrls,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._users = users
        self._wall_clock = wall_clock
        self._structure = structure
        self._files = files
        # Cada item guarda tambem quando foi lido no Servico de Usuarios.
        self._entries: TtlCache[str, tuple[DirectoryEntry, datetime]] = TtlCache(
            PROFILE_CACHE_SECONDS, clock
        )
        self._properties: TtlCache[str, StructureRef] = TtlCache(NAME_CACHE_SECONDS, clock)
        self._job_titles: TtlCache[str, StructureRef] = TtlCache(NAME_CACHE_SECONDS, clock)
        self._photo_urls: TtlCache[str, str] = TtlCache(PHOTO_URL_CACHE_SECONDS, clock)

    def directory_entries(
        self, user_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, DirectoryEntry]:
        """Itens do diretorio de Usuarios, pelo cache ou por `lookupUserDirectory`.

        O identificador sem usuario nao volta. Sem Usuarios, `DependencyUnavailableError`.
        """

        snapshots = self.directory_snapshots(user_ids, correlation_id)
        return {user_id: entry for user_id, (entry, _) in snapshots.items()}

    def directory_snapshots(
        self, user_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, tuple[DirectoryEntry, datetime]]:
        """Itens do diretorio com o momento em que foram lidos no Servico de Usuarios.

        A correcao da participacao usa esse momento como `effectiveAt`: um cadastro
        guardado no cache nunca vence um aviso `syncChatMember` mais novo.
        """

        unique_ids = list(dict.fromkeys(user_ids))
        found = self._entries.get_many(unique_ids)
        missing = [user_id for user_id in unique_ids if user_id not in found]
        if missing:
            read_at = self._wall_clock()
            for entry in self._users.lookup(missing, correlation_id):
                self._entries.put(entry.id, (entry, read_at))
                found[entry.id] = (entry, read_at)
        return {user_id: found[user_id] for user_id in unique_ids if user_id in found}

    def fresh_directory_entries(
        self, user_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, DirectoryEntry]:
        """Itens do diretorio lidos agora no Servico de Usuarios, sem o cache.

        Para as decisoes que recusam uma acao pelo perfil restrito: a mudanca de
        permissao vale na requisicao seguinte (SPEC-023, FR-013, pesquisa R3). A resposta
        e guardada no cache, como em `FreshUserLookup`.
        """

        entries = self._users.lookup(list(dict.fromkeys(user_ids)), correlation_id)
        self.remember(entries)
        return {entry.id: entry for entry in entries}

    def chat_permissions(
        self, user_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, ChatPermissionFlags]:
        """Permissoes do perfil restrito pelo cache de perfis, para as telas (R3).

        Podem mostrar a regra antiga por ate 60 segundos; o servidor recusa mesmo assim.
        """

        return {
            user_id: ChatPermissionFlags.from_codes(entry.chat_permissions)
            for user_id, entry in self.directory_entries(user_ids, correlation_id).items()
        }

    def remember(self, entries: Iterable[DirectoryEntry]) -> None:
        """Guarda no cache itens que ja vieram de `listUserDirectory`."""

        read_at = self._wall_clock()
        for entry in entries:
            self._entries.put(entry.id, (entry, read_at))

    def resolve(
        self,
        user_ids: Sequence[str],
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> dict[str, ChatProfile]:
        """Perfis dos colaboradores informados; o identificador sem usuario nao volta."""

        entries = self.directory_entries(user_ids, correlation_id)
        return self.profiles_for(
            list(entries.values()), access_token=access_token, correlation_id=correlation_id
        )

    def profiles_for(
        self,
        entries: Sequence[DirectoryEntry],
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> dict[str, ChatProfile]:
        """Completa itens do diretorio com cargo, propriedade e foto."""

        properties = self.properties(
            [e.property_id for e in entries if e.property_id], correlation_id
        )
        job_titles = self.job_titles(
            [e.job_title_id for e in entries if e.job_title_id], correlation_id
        )
        photo_urls = self._photo_urls_for(entries, access_token, correlation_id)

        profiles: dict[str, ChatProfile] = {}
        for entry in entries:
            property_ref = properties.get(entry.property_id) if entry.property_id else None
            job_title_ref = job_titles.get(entry.job_title_id) if entry.job_title_id else None
            profiles[entry.id] = ChatProfile(
                id=entry.id,
                # Quem nao concluiu o autocadastro ainda nao tem nome (contrato de Usuarios).
                name=entry.name or "",
                status=profile_status(entry.status),
                photo_url=photo_urls.get(entry.id),
                job_title=NamedRef(job_title_ref.id, job_title_ref.name) if job_title_ref else None,
                property=NamedRef(property_ref.id, property_ref.name) if property_ref else None,
            )
        return profiles

    def properties(
        self, property_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, StructureRef]:
        """Propriedades por identificador; vazio para o que Estrutura nao devolver."""

        return self._structure_refs(
            property_ids, self._properties, self._structure.lookup_properties, correlation_id
        )

    def properties_or_unavailable(
        self, property_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, StructureRef]:
        """Como `properties`, mas sem Estrutura Organizacional lanca
        `DependencyUnavailableError` (HTTP 503): para o filtro por tipo de propriedade de
        Solicitacoes, que nao pode ser aplicado sem ela (SPEC-023, R10)."""

        unique_ids = list(dict.fromkeys(property_ids))
        found = self._properties.get_many(unique_ids)
        missing = [item_id for item_id in unique_ids if item_id not in found]
        if missing:
            for ref in self._structure.lookup_properties(missing, correlation_id):
                self._properties.put(ref.id, ref)
                found[ref.id] = ref
        return found

    def job_titles(
        self, job_title_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, StructureRef]:
        return self._structure_refs(
            job_title_ids, self._job_titles, self._structure.lookup_job_titles, correlation_id
        )

    def _structure_refs(
        self,
        ids: Sequence[str],
        cache: TtlCache[str, StructureRef],
        fetch: Callable[[Sequence[str], str | None], list[StructureRef]],
        correlation_id: str | None,
    ) -> dict[str, StructureRef]:
        unique_ids = list(dict.fromkeys(ids))
        found = cache.get_many(unique_ids)
        missing = [item_id for item_id in unique_ids if item_id not in found]
        if missing:
            try:
                fetched = fetch(missing, correlation_id)
            except DependencyUnavailableError:
                # Sem Estrutura Organizacional, o perfil sai sem cargo e propriedade.
                fetched = []
            for ref in fetched:
                cache.put(ref.id, ref)
                found[ref.id] = ref
        return found

    def _photo_urls_for(
        self,
        entries: Sequence[DirectoryEntry],
        access_token: str | None,
        correlation_id: str | None,
    ) -> dict[str, str]:
        file_ids = {e.photo_file_id for e in entries if e.photo_file_id}
        urls = self._photo_urls.get_many(file_ids)
        missing = sorted(file_ids - urls.keys())
        if missing:
            with ThreadPoolExecutor(max_workers=min(PHOTO_URL_WORKERS, len(missing))) as pool:
                pending = {
                    file_id: pool.submit(
                        self._files.issue_read_url, file_id, access_token, correlation_id
                    )
                    for file_id in missing
                }
            for file_id, future in pending.items():
                try:
                    url = future.result()
                except DependencyUnavailableError:
                    # Sem Arquivos, a foto sai sem URL. O circuit breaker do cliente faz
                    # as chamadas seguintes falharem logo.
                    continue
                if url is not None:
                    self._photo_urls.put(file_id, url)
                    urls[file_id] = url
        return {
            e.id: urls[e.photo_file_id]
            for e in entries
            if e.photo_file_id and e.photo_file_id in urls
        }
