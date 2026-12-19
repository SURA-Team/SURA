"""Marcacao de perfil restrito dos colegas para a presenca (SPEC-027, T042).

Le `chatPermissions` (`chat.restrictedProfile.apply`) pelo cache de perfis de 60 s do
`ProfileResolver` (ADR-045, item 6; SPEC-023). O colega que o Servico de Usuarios nao
devolve fica fora do resultado e, para a presenca, sem indicador (falha fechada). A falha
do Servico de Usuarios sobe, e o `PresenceService` trata todos como nao conferidos.
"""

from __future__ import annotations

from collections.abc import Sequence

from chat_api.application.profile_resolver import ProfileResolver


class ProfileRestrictedLookup:
    def __init__(self, profiles: ProfileResolver) -> None:
        self._profiles = profiles

    def restricted(
        self, user_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, bool]:
        flags = self._profiles.chat_permissions(list(user_ids), correlation_id)
        return {user_id: flag.restricted for user_id, flag in flags.items()}
