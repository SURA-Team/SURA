"""Reconciliacao da participacao com o Servico de Usuarios (pesquisa da SPEC-022, R3).

Uma passagem:

1. percorre todas as paginas de `listUserDirectory` (todos os ativos) e aplica a lotacao
   de cada um, so quando o Chat estiver diferente;
2. para quem esta ativo no Chat e sumiu da lista, confere em `lookupUserDirectory`: quem
   ficou `inactive`, ou nao existe mais, sai dos grupos e canais; as demais situacoes
   (convite, bloqueado) nao mudam a participacao (modelo de dados, `chat_members`).

Antes de tudo, a passagem apaga os tickets da conexao em tempo real ja vencidos
(SPEC-024, pesquisa R12) e as previas de link vencidas que nao entraram em mensagem
(SPEC-032, N13), com as imagens buscadas fora da janela do limite da rota da imagem: a
limpeza nao depende do Servico de Usuarios.

Depois, o passo da situacao das propriedades (SPEC-026, pesquisa R4; DEC-036 q2 e DEC-038
q1): consulta `lookupPropertiesByIds` dos canais de propriedade, em lotes de ate 100, e,
na primeira vez que ve a propriedade `inactive`, grava `property_inactivated_at` e o item
`propertyInactivated` do historico, numa transacao por canal. Vendo-a `active` de novo,
limpa a coluna, sem item. Sem resposta de Estrutura Organizacional, nada e gravado e a
passagem termina com falha; a propriedade que Estrutura nao devolve fica como esta.

Com o banco vazio, a passagem faz a carga inicial. Uma segunda passagem sem mudancas em
Usuarios nao grava nada. Uma falha num colaborador nao interrompe a passagem.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.application.ports.directory import (
    LOOKUP_MAX_IDS,
    StructureLookup,
    StructureRef,
    UserDirectory,
)
from chat_api.application.ports.repositories import PropertyChannel, UnitOfWork
from chat_api.domain.history import HistoryAction, HistoryEntry
from chat_api.domain.link_preview import rate_limit_window_start
from chat_api.domain.member import MemberStatus

PAGE_SIZE = 100
ACTIVE = "active"
INACTIVE = "inactive"


@dataclass
class ReconciliationReport:
    """Resumo da passagem, para o log; nunca leva nome, e-mail ou telefone."""

    checked: int = 0
    changed: int = 0
    inactivated: int = 0
    unchanged_other_status: int = 0
    expired_tickets_deleted: int = 0
    expired_link_previews_deleted: int = 0
    failures: list[tuple[str, str]] = field(default_factory=list)
    # Passo da situacao das propriedades (SPEC-026, pesquisa R4).
    property_channels_checked: int = 0
    properties_inactivated: int = 0
    properties_reactivated: int = 0
    property_failures: int = 0
    # Dependencia que nao respondeu no passo das propriedades; nada foi gravado nele.
    property_lookup_unavailable: str | None = None


class MemberReconciliation:
    def __init__(
        self,
        users: UserDirectory,
        unit_of_work: UnitOfWork,
        member_sync: MemberSyncService,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        *,
        structure: StructureLookup | None = None,
    ) -> None:
        self._clock = clock
        self._users = users
        self._unit_of_work = unit_of_work
        self._member_sync = member_sync
        # Sem `structure`, a passagem nao confere a situacao das propriedades.
        self._structure = structure

    def run_pass(self, correlation_id: str | None) -> ReconciliationReport:
        """Uma passagem. `DependencyUnavailableError` de Usuarios interrompe a passagem."""

        report = ReconciliationReport()
        seen: set[str] = set()

        with self._unit_of_work() as repos:
            report.expired_tickets_deleted = repos.realtime.delete_expired_tickets()
            report.expired_link_previews_deleted = (
                repos.link_previews.delete_expired_unattached(self._clock())
            )
            repos.link_previews.delete_image_fetches_before(
                rate_limit_window_start(self._clock())
            )

        # Antes dos colaboradores: Usuarios fora do ar nao impede o aviso (SPEC-026, R4).
        self._sync_property_channels(report, correlation_id)

        page = 1
        while True:
            read_at = self._clock()
            result = self._users.list_active(
                search=None, page=page, page_size=PAGE_SIZE, correlation_id=correlation_id
            )
            for entry in result.items:
                if entry.id in seen or entry.status != ACTIVE:
                    continue
                seen.add(entry.id)
                self._apply(
                    report,
                    entry.id,
                    MemberStatus.ACTIVE,
                    entry.property_id,
                    correlation_id,
                    read_at,
                )
            # Pagina alem da ultima devolve a ultima: para aqui.
            if result.total_pages <= page or not result.items:
                break
            page += 1

        with self._unit_of_work() as repos:
            missing = [
                user_id
                for user_id in repos.members.list_active_user_ids()
                if user_id not in seen
            ]

        for start in range(0, len(missing), LOOKUP_MAX_IDS):
            chunk = missing[start : start + LOOKUP_MAX_IDS]
            read_at = self._clock()
            found = {entry.id: entry for entry in self._users.lookup(chunk, correlation_id)}
            for user_id in chunk:
                entry = found.get(user_id)
                if entry is None or entry.status == INACTIVE:
                    self._apply(
                        report, user_id, MemberStatus.INACTIVE, None, correlation_id, read_at
                    )
                    report.inactivated += 1
                elif entry.status == ACTIVE:
                    # Ficou ativo entre a lista e a consulta.
                    self._apply(
                        report,
                        user_id,
                        MemberStatus.ACTIVE,
                        entry.property_id,
                        correlation_id,
                        read_at,
                    )
                else:
                    report.unchanged_other_status += 1

        return report

    def _sync_property_channels(
        self, report: ReconciliationReport, correlation_id: str | None
    ) -> None:
        """Passo da situacao das propriedades (SPEC-026, pesquisa R4; T042).

        Todas as consultas a Estrutura vem antes de qualquer gravacao: sem resposta,
        nada e gravado. Cada canal grava na propria transacao; uma falha num canal nao
        interrompe o passo, e o canal volta na passagem seguinte.
        """

        if self._structure is None:
            return
        with self._unit_of_work() as repos:
            channels = repos.conversations.list_property_channels()
        if not channels:
            return

        found: dict[str, StructureRef] = {}
        property_ids = list(dict.fromkeys(channel.property_id for channel in channels))
        try:
            for start in range(0, len(property_ids), LOOKUP_MAX_IDS):
                chunk = property_ids[start : start + LOOKUP_MAX_IDS]
                for ref in self._structure.lookup_properties(chunk, correlation_id):
                    found[ref.id] = ref
        except DependencyUnavailableError as exc:
            report.property_lookup_unavailable = exc.dependency
            return

        for channel in channels:
            ref = found.get(channel.property_id)
            if ref is None:
                continue
            report.property_channels_checked += 1
            try:
                self._apply_property_status(report, channel, ref.status, correlation_id)
            # Uma falha nao interrompe o passo: o canal volta na proxima passagem.
            except Exception:  # noqa: BLE001
                report.property_failures += 1

    def _apply_property_status(
        self,
        report: ReconciliationReport,
        channel: PropertyChannel,
        status: str,
        correlation_id: str | None,
    ) -> None:
        if status == INACTIVE and not channel.inactivated:
            with self._unit_of_work() as repos:
                at = self._clock()
                # `UPDATE ... WHERE property_inactivated_at IS NULL RETURNING`: a segunda
                # passagem, inclusive concorrente, nao grava de novo.
                if repos.conversations.mark_property_inactivated(channel.conversation_id, at):
                    repos.history.append(
                        channel.conversation_id,
                        HistoryEntry(
                            HistoryAction.PROPERTY_INACTIVATED,
                            at,
                            correlation_id=correlation_id,
                        ),
                    )
                    report.properties_inactivated += 1
        elif status == ACTIVE and channel.inactivated:
            # Reativacao: so limpa a coluna, sem item (DEC-038 trata so da inativacao).
            with self._unit_of_work() as repos:
                if repos.conversations.clear_property_inactivated(channel.conversation_id):
                    report.properties_reactivated += 1

    def _apply(
        self,
        report: ReconciliationReport,
        user_id: str,
        status: MemberStatus,
        property_id: str | None,
        correlation_id: str | None,
        read_at: datetime,
    ) -> None:
        report.checked += 1
        try:
            result = self._member_sync.apply_if_changed(
                user_id, status, property_id, correlation_id, read_at
            )
        # Uma falha nao interrompe a passagem: o colaborador volta na proxima.
        except Exception as exc:  # noqa: BLE001
            report.failures.append((user_id, type(exc).__name__))
            return
        if result.changed:
            report.changed += 1


ReconciliationFactory = Callable[[], MemberReconciliation]
