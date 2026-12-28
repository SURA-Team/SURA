"""Registrador do historico (SPEC-012, T008; research D3 e FR-014)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from uuid import UUID

from org_api.application.history_recorder import NO_HISTORY, HistoryRecorder
from org_api.application.ports.user_lookup import (
    UserLookupItem,
    UserLookupUnavailableError,
)
from org_api.domain.history import (
    HistoryActor,
    HistoryContext,
    HistoryEntry,
    HistoryOrigin,
    HistoryReference,
    property_managers_entries,
)
from org_api.domain.property_managers import PropertyManagerAssignment

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


class _Lookup:
    """`lookupUsersByIds` controlado: `fails_at` e a chamada, a partir de 1, que falha."""

    def __init__(self, names: Mapping[str, str] | None = None, fails_at: int = 0) -> None:
        self._names = names
        self._fails_at = fails_at
        self.calls: list[list[str]] = []

    def lookup(
        self,
        user_ids: Sequence[str],
        property_id: str | None = None,
        sector_id: str | None = None,
    ) -> dict[str, UserLookupItem]:
        self.calls.append(list(user_ids))
        if len(self.calls) == self._fails_at:
            raise UserLookupUnavailableError
        names = self._names if self._names is not None else {item: item for item in user_ids}

        return {
            user_id: UserLookupItem(user_id, names[user_id], False)
            for user_id in user_ids
            if user_id in names
        }


def _managers(*user_ids: str) -> tuple[PropertyManagerAssignment, ...]:
    return tuple(
        PropertyManagerAssignment(user_id, primary=position == 0)
        for position, user_id in enumerate(user_ids)
    )


def _names(lookup: _Lookup, **arguments) -> Mapping[str, str | None]:
    """Os nomes que chegam ao construtor dos itens."""

    seen: list[HistoryContext] = []

    def build(context: HistoryContext) -> tuple[HistoryEntry, ...]:
        seen.append(context)
        return ()

    HistoryRecorder(lookup).prepare(build, occurred_at=NOW, **arguments)()

    return seen[0].user_names


def test_UmaConsultaSoPorOperacaoAntesDaTransacao() -> None:
    lookup = _Lookup({"autor": "Marina", "user-a": "Ana", "user-b": "Bruno"})

    history = HistoryRecorder(lookup).prepare(
        property_managers_entries,
        actor_id="autor",
        occurred_at=NOW,
        user_ids=["user-a", "user-b", "user-a", "autor"],
    )
    assert lookup.calls == [["autor", "user-a", "user-b"]]

    [entry] = history(
        "p-1", _managers("user-a"), _managers("user-b"), HistoryOrigin.USER_INACTIVATED
    )

    assert len(lookup.calls) == 1
    assert entry.actor == HistoryActor("autor", "Marina")
    assert entry.occurred_at == NOW
    assert entry.origin is HistoryOrigin.USER_INACTIVATED
    assert entry.changes[0].previous_references == (HistoryReference("user-a", "Ana"),)
    assert entry.changes[0].new_references == (HistoryReference("user-b", "Bruno"),)
    assert str(UUID(entry.entry_id)) == entry.entry_id


def test_NomeJaConhecidoEReaproveitado() -> None:
    lookup = _Lookup({"autor": "Marina"})

    names = _names(
        lookup,
        actor_id="autor",
        user_ids=["user-a", "user-sem-nome"],
        known_names={"user-a": "Ana", "user-sem-nome": None},
    )

    # O nulo de quem ainda nao concluiu o autocadastro tambem e conhecido.
    assert lookup.calls == [["autor"]]
    assert names == {"autor": "Marina", "user-a": "Ana", "user-sem-nome": None}


def test_ComTodosOsNomesConhecidosNaoConsulta() -> None:
    lookup = _Lookup()

    _names(lookup, actor_id="autor", user_ids=["autor"], known_names={"autor": "Marina"})

    assert lookup.calls == []


def test_ServicoDeUsuariosForaDeixaONomeNuloSemImpedirAAlteracao() -> None:
    history = HistoryRecorder(_Lookup(fails_at=1)).prepare(
        property_managers_entries,
        actor_id="autor",
        occurred_at=NOW,
        user_ids=["user-a", "user-b"],
        known_names={"user-b": "Bruno"},
    )

    [entry] = history("p-1", _managers("user-a"), _managers("user-b"))

    assert entry.actor == HistoryActor("autor", None)
    assert entry.changes[0].previous_references == (HistoryReference("user-a", None),)
    # O que ja se sabia continua no item.
    assert entry.changes[0].new_references == (HistoryReference("user-b", "Bruno"),)


def test_PessoaQueNaoVoltaNaConsultaOuSoApareceNaTransacaoFicaSemNome() -> None:
    history = HistoryRecorder(_Lookup({"autor": "Marina"})).prepare(
        property_managers_entries, actor_id="autor", occurred_at=NOW, user_ids=["user-x"]
    )

    [entry] = history("p-1", _managers("user-x"), _managers("user-y"))

    assert entry.actor == HistoryActor("autor", "Marina")
    assert entry.changes[0].previous_references == (HistoryReference("user-x", None),)
    assert entry.changes[0].new_references == (HistoryReference("user-y", None),)


def test_ParaNoPrimeiroLoteQueFalharEGuardaOsNomesDosAnteriores() -> None:
    lookup = _Lookup(fails_at=2)

    names = _names(lookup, actor_id="autor", user_ids=[f"user-{n}" for n in range(250)])

    assert [len(call) for call in lookup.calls] == [100, 100]
    assert set(names) == {"autor", *(f"user-{n}" for n in range(99))}


def test_AutorSemIdentificadorNaoEConsultado() -> None:
    lookup = _Lookup()

    _names(lookup, actor_id="")

    assert lookup.calls == []


def test_EscritorVazioNaoDevolveItemComNenhumEfeito() -> None:
    assert NO_HISTORY() == ()
    assert NO_HISTORY(None, object(), ended=()) == ()
