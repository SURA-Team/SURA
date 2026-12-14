"""Regras puras das mensagens fixadas, favoritas e categorias (SPEC-034).

Sem banco nem HTTP (modelo de dados da SPEC-034, "Dominio — regras puras"):

- `PinDuration` e `pin_expires_at`: o prazo da fixada (DEC-018 q3). O caso de uso usa a
  hora do banco; a regra so soma o intervalo. `always` nao vence;
- `MAX_PINNED_MESSAGES`: ate 3 fixadas vigentes por conversa (pesquisa R3);
- `normalize_category_name` e `category_name_key`: o nome da categoria e a chave do nome
  repetido (pesquisa R10). O nome e gravado como foi escrito, sem os espacos do comeco e
  do fim; a chave aplica NFKC, reduz os espacos internos a um e usa `casefold()`. Acentos
  contam: um nome com acento e o mesmo nome sem acento sao diferentes;
- `MAX_CATEGORIES_PER_USER`: ate 20 categorias por pessoa.

`can_pin_messages` e `pin_refusal` entram neste arquivo na T023.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

MAX_PINNED_MESSAGES = 3
MAX_CATEGORIES_PER_USER = 20
MAX_CATEGORY_NAME_LENGTH = 40


class PinDuration(StrEnum):
    """Por quanto tempo a mensagem fica fixada (`PinDuration` do contrato)."""

    ONE_DAY = "oneDay"
    SEVEN_DAYS = "sevenDays"
    ALWAYS = "always"


PIN_DURATION_INTERVALS: dict[PinDuration, timedelta | None] = {
    PinDuration.ONE_DAY: timedelta(hours=24),
    PinDuration.SEVEN_DAYS: timedelta(days=7),
    PinDuration.ALWAYS: None,
}


def pin_expires_at(duration: PinDuration, pinned_at: datetime) -> datetime | None:
    """Quando a fixacao vence: `pinned_at` + 24 horas ou + 7 dias; nada em `always`."""

    interval = PIN_DURATION_INTERVALS[duration]
    return None if interval is None else pinned_at + interval


class CategoryNameProblem(StrEnum):
    BLANK = "blank"
    TOO_LONG = "tooLong"
    CONTROL_CHARACTER = "controlCharacter"


class InvalidCategoryNameError(ValueError):
    """Nome recusado (HTTP 400 `VALIDATION_ERROR` no campo `name`)."""

    def __init__(self, problem: CategoryNameProblem) -> None:
        super().__init__(problem.value)
        self.problem = problem


def normalize_category_name(name: str) -> str:
    """O nome a gravar: sem os espacos do comeco e do fim, conferido.

    - de 1 a 40 pontos de codigo depois do `strip()`;
    - sem caractere de controle (categoria Unicode `Cc`), nem quebra de linha nem
      tabulacao. Os de formatacao (`Cf`), como o que une emoji compostos, sao aceitos.
    """

    stripped = name.strip()
    if not stripped:
        raise InvalidCategoryNameError(CategoryNameProblem.BLANK)
    if len(stripped) > MAX_CATEGORY_NAME_LENGTH:
        raise InvalidCategoryNameError(CategoryNameProblem.TOO_LONG)
    if any(unicodedata.category(char) == "Cc" for char in stripped):
        raise InvalidCategoryNameError(CategoryNameProblem.CONTROL_CHARACTER)
    return stripped


def category_name_key(name: str) -> str:
    """Chave do nome repetido: NFKC, espacos internos reduzidos a um e `casefold()`."""

    return " ".join(unicodedata.normalize("NFKC", name).split()).casefold()


@dataclass(frozen=True, slots=True)
class CategoryRef:
    """Categoria so com o identificador e o nome (`MessageCategoryRef`)."""

    id: str
    name: str


@dataclass(frozen=True, slots=True)
class ViewerMarks:
    """Marcacoes pessoais de uma pessoa numa mensagem (`MessageViewerMarks`).

    As categorias vem da mais antiga para a mais nova, como a lista de categorias.
    """

    favorite: bool = False
    categories: tuple[CategoryRef, ...] = ()


NO_MARKS = ViewerMarks()
