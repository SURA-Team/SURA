"""Regras do `ReceiptService` sem banco (SPEC-025, T055 e T058; pesquisa R6, decisao D4).

- em Solicitacoes (`RequestStatusReader` diferente de `accepted`), a leitura grava so a
  entrega (cenario 3.2, FR-005);
- a leitura no aceite avisa o autor e registra a origem `accept`;
- o canal fica fora da leitura e da leitura no aceite (FR-004).
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from chat_api.application.ports.repositories import ReceiptChange
from chat_api.application.receipt_service import ReceiptService
from chat_api.domain.conversation import ConversationType


class _Reader:
    def __init__(self, status: str) -> None:
        self.status = status

    def request_status(self, repositories: Any, conversation_id: str, user_id: str) -> str:
        return self.status


class _Log:
    def __init__(self) -> None:
        self.recorded_calls: list[dict[str, Any]] = []

    def recorded(self, **fields: Any) -> None:
        self.recorded_calls.append(fields)

    def failed(self, **fields: Any) -> None:
        raise AssertionError(fields)


class _Receipts:
    def __init__(self) -> None:
        self.read_calls: list[dict[str, Any]] = []
        self.accept_calls: list[str] = []

    def record_read(
        self, conversation_id: str, recipient: str, after: int, up_to: int, *, hide_read: bool
    ) -> ReceiptChange:
        self.read_calls.append({"hide_read": hide_read, "range": (after, up_to)})
        return ReceiptChange(from_seq=after + 1, to_seq=up_to, messages=up_to - after)

    def record_read_on_accept(self, conversation_id: str, recipient: str) -> ReceiptChange:
        self.accept_calls.append(recipient)
        return ReceiptChange(from_seq=1, to_seq=2, messages=2)


class _Notifier:
    def __init__(self) -> None:
        self.calls: list[tuple[Any, ...]] = []

    def notify_receipts(self, *args: Any) -> None:
        self.calls.append(args)


def _repos() -> Any:
    return SimpleNamespace(receipts=_Receipts(), notifier=_Notifier())


def _conversation(conversation_type: ConversationType) -> Any:
    return SimpleNamespace(id="conv-1", shape=SimpleNamespace(type=conversation_type))


@pytest.mark.parametrize(
    ("status", "hidden"), [("pending", True), ("archived", True), ("accepted", False)]
)
def test_cenario_3_2_leitura_em_solicitacoes_grava_so_a_entrega(
    status: str, hidden: bool
) -> None:
    repos = _repos()
    service = ReceiptService(None, _Reader(status), _Log())  # type: ignore[arg-type]

    change = service.record_read(
        repos,
        conversation=_conversation(ConversationType.DIRECT),
        recipient_user_id="u-2",
        previous_seq=0,
        current_seq=2,
        correlation_id=None,
    )

    assert change is not None
    assert repos.receipts.read_calls == [{"hide_read": hidden, "range": (0, 2)}]
    assert repos.notifier.calls == [("conv-1", "u-2", 1, 2, None)]


def test_leitura_no_aceite_avisa_e_registra_a_origem() -> None:
    repos = _repos()
    log = _Log()
    service = ReceiptService(None, _Reader("accepted"), log)  # type: ignore[arg-type]

    change = service.record_read_on_accept(
        repos,
        conversation=_conversation(ConversationType.DIRECT),
        recipient_user_id="u-2",
        correlation_id="c-1",
    )

    assert change is not None
    assert repos.notifier.calls == [("conv-1", "u-2", 1, 2, "c-1")]
    assert [c["origin"] for c in log.recorded_calls] == ["accept"]


def test_canal_fica_fora_da_leitura_e_do_aceite() -> None:
    repos = _repos()
    service = ReceiptService(None, _Reader("accepted"), _Log())  # type: ignore[arg-type]
    channel = _conversation(ConversationType.CHANNEL)

    assert (
        service.record_read(
            repos,
            conversation=channel,
            recipient_user_id="u-2",
            previous_seq=0,
            current_seq=5,
            correlation_id=None,
        )
        is None
    )
    assert (
        service.record_read_on_accept(
            repos, conversation=channel, recipient_user_id="u-2", correlation_id=None
        )
        is None
    )
    assert repos.receipts.read_calls == [] and repos.receipts.accept_calls == []
    assert repos.notifier.calls == []
