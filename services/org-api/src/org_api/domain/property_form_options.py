"""Valores de preenchimento do formulario de propriedade (`getPropertyFormOptions`).

`value` e o valor canonico do contrato, nao traduzido; `label` e o rotulo em portugues do
Brasil, como na Especificacao de UX/UI de Estrutura Organizacional (TASK-ORG-020).
"""

from __future__ import annotations

from dataclasses import dataclass

from org_api.domain.brazilian_states import list_states
from org_api.domain.property import PropertyStatus, PropertyType


@dataclass(frozen=True, slots=True)
class SelectOption:
    """Opcao de selecao com rotulo e valor (`SelectOption` do contrato)."""

    label: str
    value: str


@dataclass(frozen=True, slots=True)
class PropertyFormOptions:
    """Tipos, situacoes e unidades federativas do formulario de propriedade."""

    types: tuple[SelectOption, ...]
    statuses: tuple[SelectOption, ...]
    states: tuple[SelectOption, ...]


_TYPES = (
    SelectOption("Hotel", PropertyType.HOTEL.value),
    SelectOption("Sede", PropertyType.HEADQUARTERS.value),
)

# So as situacoes aceitas no cadastro (`RN-ORG-199`). `inactive` fica de fora, porque a
# inativacao tem rota propria (TASK-ORG-020, D5).
_STATUSES = (
    SelectOption("Ativa", PropertyStatus.ACTIVE.value),
    SelectOption("Em implantação", PropertyStatus.IMPLEMENTATION.value),
)


def property_form_options() -> PropertyFormOptions:
    """Devolve as opcoes do formulario; as UFs saem com a sigla em `value`, como "PR"."""

    return PropertyFormOptions(
        types=_TYPES,
        statuses=_STATUSES,
        states=tuple(
            SelectOption(f"{state.code} — {state.name}", state.code) for state in list_states()
        ),
    )
