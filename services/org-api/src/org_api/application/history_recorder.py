"""Registrador unico do historico da Estrutura Organizacional (SPEC-012, D3; ADR-058).

Todo servico que altera propriedade, setor, cargo, vinculo ou responsavel pede ao
`HistoryRecorder` o `history` que entrega ao repositorio. Os nomes das pessoas sao obtidos
antes da transacao, e o repositorio monta e grava os itens dentro dela.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import datetime
from typing import Any, Concatenate
from uuid import uuid4

from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.user_lookup import (
    UserLookup,
    UserLookupUnavailableError,
)
from org_api.domain.history import HistoryActor, HistoryContext, HistoryEntry

# Maximo de identificadores por chamada de `lookupUsersByIds`. O lote e dividido aqui, e nao
# so no cliente, para a falha de um lote nao perder os nomes dos anteriores: o item nao e
# preenchido depois (ADR-058).
HISTORY_NAMES_BATCH_SIZE = 100


def NO_HISTORY(*_effects: Any, **_named_effects: Any) -> tuple[HistoryEntry, ...]:
    """Escritor vazio, para quem grava sem historico de forma explicita (`seed_local.py` e
    testes). Codigo de uso normal nao o usa (SC-001)."""

    return ()


def _new_entry_id() -> str:
    return str(uuid4())


class HistoryRecorder:
    """Monta o `history` de uma operacao, com o autor, o instante e os nomes."""

    def __init__(
        self,
        user_lookup: UserLookup,
        entry_id_factory: Callable[[], str] = _new_entry_id,
    ) -> None:
        self._user_lookup = user_lookup
        self._entry_id_factory = entry_id_factory

    def prepare[**EffectsP](
        self,
        build: Callable[Concatenate[HistoryContext, EffectsP], Iterable[HistoryEntry]],
        *,
        actor_id: str,
        occurred_at: datetime,
        user_ids: Iterable[str] = (),
        known_names: Mapping[str, str | None] | None = None,
    ) -> HistoryWriter:
        """Devolve o escritor que o repositorio chama com os efeitos da transacao.

        Deve ser chamado antes da transacao, porque consulta o Servico de Usuarios: uma
        consulta por operacao, com o autor e `user_ids` (os responsaveis anteriores e os
        novos). `known_names` sao os nomes ja obtidos na operacao, que nao sao consultados
        de novo, inclusive o nulo de quem ainda nao tem nome.

        `build` e uma funcao de `domain/history.py`, ou uma composicao delas, e recebe o
        contexto e os efeitos:

            history = recorder.prepare(
                property_entries, actor_id=..., occurred_at=updated.updated_at, user_ids=...
            )
            repository.save(updated, history)  # dentro da transacao: history(previous, updated)

        O nome que nao veio, inclusive o de quem so aparece na transacao, fica nulo e nao
        impede a alteracao (FR-014).
        """

        names = self._names([actor_id, *user_ids], known_names or {})
        context = HistoryContext(
            actor=HistoryActor(actor_id, names.get(actor_id)),
            occurred_at=occurred_at,
            new_entry_id=self._entry_id_factory,
            user_names=names,
        )

        def write(*effects: EffectsP.args, **named: EffectsP.kwargs) -> tuple[HistoryEntry, ...]:
            return tuple(build(context, *effects, **named))

        return write

    def _names(
        self, user_ids: Iterable[str], known_names: Mapping[str, str | None]
    ) -> dict[str, str | None]:
        """Nomes conhecidos mais os consultados; para no primeiro lote que falhar."""

        names = dict(known_names)
        missing = [
            user_id for user_id in dict.fromkeys(user_ids) if user_id and user_id not in names
        ]

        for start in range(0, len(missing), HISTORY_NAMES_BATCH_SIZE):
            try:
                found = self._user_lookup.lookup(missing[start : start + HISTORY_NAMES_BATCH_SIZE])
            except UserLookupUnavailableError:
                break
            names.update({user_id: item.name for user_id, item in found.items()})

        return names
