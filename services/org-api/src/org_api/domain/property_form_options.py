"""Valores de preenchimento do formulario de propriedade (`getPropertyFormOptions`).

`value` e o valor canonico do contrato, nao traduzido; `label` e o rotulo em portugues do
Brasil, como na Especificacao de UX/UI de Estrutura Organizacional (TASK-ORG-020).
"""

from __future__ import annotations

from dataclasses import dataclass

from org_api.domain.brazilian_states import REGION_LABELS, list_states
from org_api.domain.property import PropertyType


@dataclass(frozen=True, slots=True)
class SelectOption:
    """Opcao de selecao com rotulo e valor (`SelectOption` do contrato)."""

    label: str
    value: str


@dataclass(frozen=True, slots=True)
class PropertyFormOptions:
    """Tipos, unidades federativas e regioes do formulario de propriedade.

    Sem situacoes: a propriedade nasce Ativa e a situacao nao e escolhida no formulario
    (ADR-037, item 4).
    """

    types: tuple[SelectOption, ...]
    states: tuple[SelectOption, ...]
    regions: tuple[SelectOption, ...]


_TYPES = (
    SelectOption("Hotel", PropertyType.HOTEL.value),
    SelectOption("Sede", PropertyType.HEADQUARTERS.value),
)


# As cinco regioes, sempre todas e na ordem do filtro (DOC-060, q5 e q6). "Todas as
# regioes" e a ausencia do filtro, e nao um valor.
_REGIONS = tuple(SelectOption(label, region.value) for region, label in REGION_LABELS.items())


def property_form_options() -> PropertyFormOptions:
    """Devolve as opcoes do formulario; as UFs saem com a sigla em `value`, como "PR"."""

    return PropertyFormOptions(
        types=_TYPES,
        states=tuple(
            SelectOption(f"{state.code} — {state.name}", state.code) for state in list_states()
        ),
        regions=_REGIONS,
    )
