"""Contagem de colaboradores enquanto o cliente do Servico de Usuarios nao existe.

O cliente HTTP da consulta de vinculos e contagens e a TASK-ORG-005, que depende do
contrato do Servico de Usuarios (TASK-DOC-030). Ate la, este adaptador responde como
um Servico de Usuarios indisponivel: a listagem segue sem a contagem e a inativacao e
impedida, em modo fail closed.
"""

from __future__ import annotations

from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
)


class UnavailableCollaboratorCounter:
    """Adaptador que sempre informa o Servico de Usuarios como indisponivel."""

    def count_active_collaborators(self, property_id: str) -> int:
        del property_id

        raise CollaboratorCountUnavailableError
