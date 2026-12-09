"""Conversao das opcoes do formulario e dos responsaveis de propriedade para o contrato."""

from __future__ import annotations

from typing import Any

from org_api.application.ports.property_manager_directory import PropertyManager
from org_api.domain.property_form_options import PropertyFormOptions, SelectOption


def present_form_options(options: PropertyFormOptions) -> dict[str, Any]:
    """Monta `data` de `getPropertyFormOptions`, com listas de `SelectOption`."""

    return {
        "types": [_present_option(option) for option in options.types],
        "statuses": [_present_option(option) for option in options.statuses],
        "states": [_present_option(option) for option in options.states],
        "regions": [_present_option(option) for option in options.regions],
    }


def present_managers(managers: tuple[PropertyManager, ...]) -> dict[str, Any]:
    """Monta `data` de `listPropertyManagers`; `phone` e `email` sem valor ficam de fora."""

    return {"items": [_present_manager(manager) for manager in managers]}


def _present_option(option: SelectOption) -> dict[str, str]:
    return {"label": option.label, "value": option.value}


def _present_manager(manager: PropertyManager) -> dict[str, str]:
    body = {"id": manager.id, "name": manager.name}
    # Os nomes do vinculo saem; os identificadores, nao (SPEC-013, research D10).
    optional = {
        "phone": manager.phone,
        "email": manager.email,
        "jobTitleName": manager.job_title_name,
        "linkPropertyName": manager.link_property_name,
    }
    body.update({key: value for key, value in optional.items() if value is not None})

    return body
