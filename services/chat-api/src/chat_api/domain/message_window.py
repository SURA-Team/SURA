"""Janela de mensagens de `listConversationMessages` (SPEC-026, pesquisa R2; decisao D2).

Regras puras, sem banco: o repositorio so traduz em consulta o ponto de corte e o tamanho
de cada lado, e devolve as linhas de cada lado para `assemble`.

- No maximo um modo por chamada, entre `afterSeq`, `beforeSeq` e `aroundSeq`; com dois ou
  mais, o erro aponta o segundo, nessa ordem.
- Cada modo divide as mensagens visiveis num ponto de corte (`split`): o lado de antes
  tem `seq < split`, o de depois, `seq >= split`.
  - sem parametro (`latest`): sem corte; as `limit` mais recentes, nada depois;
  - `afterSeq` (exclusivo): corte em `afterSeq + 1`; as `limit` primeiras depois dele;
  - `beforeSeq` (exclusivo): corte em `beforeSeq`; as `limit` mais proximas antes dele;
  - `aroundSeq` (inclusivo): corte em `aroundSeq`; ate `floor(limit / 2)` antes e o
    resto a partir dele. Um lado curto nao e completado pelo outro.
- `hasMoreBefore` e `hasMoreAfter` dizem se sobrou mensagem visivel em cada lado alem do
  que foi devolvido; com `items` vazio, se ha mensagem visivel antes e depois do corte.
  `hasMore` mantem o significado da SPEC-024.
- O ponto pode ser um `seq` invisivel, expurgado ou alem do ultimo: vale so como posicao.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class WindowMode(StrEnum):
    LATEST = "latest"
    AFTER = "after"
    BEFORE = "before"
    AROUND = "around"


# Ordem dos parametros na recusa de mais de um modo (pesquisa R2).
WINDOW_FIELDS = (
    (WindowMode.AFTER, "afterSeq"),
    (WindowMode.BEFORE, "beforeSeq"),
    (WindowMode.AROUND, "aroundSeq"),
)
_MINIMUM_POINT = {WindowMode.AFTER: 0, WindowMode.BEFORE: 1, WindowMode.AROUND: 1}


class WindowFieldError(ValueError):
    """Parametro de janela recusado; `field` e o nome dele no contrato."""

    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


class MultipleWindowModesError(WindowFieldError):
    """Mais de um modo na mesma chamada: `field` e o segundo, na ordem de R2."""


class InvalidWindowPointError(WindowFieldError):
    """Ponto abaixo do minimo do modo (`afterSeq` 0; `beforeSeq` e `aroundSeq` 1)."""


@dataclass(frozen=True, slots=True)
class WindowQuery:
    """Modo, ponto e tamanho pedidos."""

    mode: WindowMode
    point: int | None
    limit: int

    def __post_init__(self) -> None:
        if self.limit < 1:
            raise ValueError("limit deve ser ao menos 1.")
        if (self.mode is WindowMode.LATEST) != (self.point is None):
            raise ValueError("So o modo latest vem sem ponto.")

    @property
    def split(self) -> int | None:
        """Corte entre os lados: antes `seq < split`, depois `seq >= split`."""

        if self.point is None:
            return None
        return self.point + 1 if self.mode is WindowMode.AFTER else self.point

    @property
    def before_limit(self) -> int:
        """Quantas mensagens o lado de antes devolve, no maximo."""

        if self.mode is WindowMode.AFTER:
            return 0
        if self.mode is WindowMode.AROUND:
            return self.limit // 2
        return self.limit

    @property
    def after_limit(self) -> int:
        """Quantas mensagens o lado de depois devolve, no maximo."""

        return self.limit - self.before_limit

    @property
    def has_after_side(self) -> bool:
        """No modo `latest` nao ha lado de depois: as mais recentes sao o fim."""

        return self.mode is not WindowMode.LATEST


def window_query(
    *,
    after_seq: int | None = None,
    before_seq: int | None = None,
    around_seq: int | None = None,
    limit: int,
) -> WindowQuery:
    """Monta o pedido a partir dos parametros da operacao."""

    given = {
        WindowMode.AFTER: after_seq,
        WindowMode.BEFORE: before_seq,
        WindowMode.AROUND: around_seq,
    }
    chosen = [(mode, field) for mode, field in WINDOW_FIELDS if given[mode] is not None]
    if len(chosen) > 1:
        raise MultipleWindowModesError(chosen[1][1])
    if not chosen:
        return WindowQuery(WindowMode.LATEST, None, limit)
    mode, field = chosen[0]
    point = given[mode]
    assert point is not None
    if point < _MINIMUM_POINT[mode]:
        raise InvalidWindowPointError(field)
    return WindowQuery(mode, point, limit)


class _HasSeq(Protocol):
    @property
    def seq(self) -> int: ...


@dataclass(frozen=True, slots=True)
class MessageWindow[T: _HasSeq]:
    """Itens em ordem crescente de `seq` e se ha mais antes e depois deles."""

    items: tuple[T, ...]
    has_more_before: bool
    has_more_after: bool
    mode: WindowMode

    @property
    def has_more(self) -> bool:
        """`hasMore` da SPEC-024: o lado que o modo percorre (os dois no `aroundSeq`)."""

        if self.mode is WindowMode.AFTER:
            return self.has_more_after
        if self.mode is WindowMode.AROUND:
            return self.has_more_before or self.has_more_after
        return self.has_more_before


def assemble[T: _HasSeq](
    query: WindowQuery, before_rows: Sequence[T], after_rows: Sequence[T]
) -> MessageWindow[T]:
    """Junta os dois lados lidos pelo repositorio.

    `before_rows`: mensagens visiveis com `seq < split`, da mais proxima do corte para a
    mais distante (decrescente), ate `before_limit + 1`. `after_rows`: com `seq >= split`,
    crescente, ate `after_limit + 1`. A linha a mais de cada lado so diz se ha mais.
    """

    before = list(before_rows[: query.before_limit])
    after = list(after_rows[: query.after_limit])
    return MessageWindow(
        items=(*reversed(before), *after),
        has_more_before=len(before_rows) > query.before_limit,
        has_more_after=query.has_after_side and len(after_rows) > query.after_limit,
        mode=query.mode,
    )
