"""Permissoes declaradas pelo Servico de Chat e o usuario autenticado.

Cada servico declara em codigo as proprias permissoes (ADR-007) e as registra no Servico
de Usuarios na implantacao (ADR-030). Os codigos e as descricoes seguem o modelo de dados
da SPEC-022 e da SPEC-023 (Permissoes registradas) e o `x-sura-permissao` do contrato de Chat. Nenhuma
aceita escopo.
"""

from __future__ import annotations

from dataclasses import dataclass

# Publicar no canal geral (DEC-003 q2).
GENERAL_CHANNEL_PUBLISH = "chat.generalChannel.publish"
# Criar canal manual, com participantes selecionados (DEC-003 q4).
CHANNELS_CREATE = "chat.channels.create"
# Gerenciar participantes e quem publica em qualquer canal manual, mesmo sem ser o dono.
CHANNELS_MANAGE = "chat.channels.manage"
# Ter perfil restrito: so recebe conversa nova de quem tem RESTRICTED_PROFILES_CONTACT
# (SPEC-023, DEC-015 q1; ADR-045).
RESTRICTED_PROFILE_APPLY = "chat.restrictedProfile.apply"
# Conversar com perfis restritos e adiciona-los a grupos e canais (SPEC-023, DEC-015 q2 e
# q4; DEC-121).
RESTRICTED_PROFILES_CONTACT = "chat.restrictedProfiles.contact"
# Remover mensagens de outras pessoas em grupos e canais, a qualquer tempo (SPEC-031,
# DEC-004 q4; ADR-063, item 1). O dono do grupo e o do canal manual removem sem ela.
MESSAGES_MODERATE = "chat.messages.moderate"

PERMISSION_CATALOG: tuple[str, ...] = (
    GENERAL_CHANNEL_PUBLISH,
    CHANNELS_CREATE,
    CHANNELS_MANAGE,
    RESTRICTED_PROFILE_APPLY,
    RESTRICTED_PROFILES_CONTACT,
    MESSAGES_MODERATE,
)

PERMISSION_DESCRIPTIONS: dict[str, str] = {
    GENERAL_CHANNEL_PUBLISH: "Publicar no canal geral do Chat",
    CHANNELS_CREATE: "Criar canais com participantes selecionados no Chat",
    CHANNELS_MANAGE: (
        "Gerenciar participantes e quem publica em qualquer canal do Chat criado manualmente"
        ", e fixar e desafixar mensagens em qualquer canal"
    ),
    RESTRICTED_PROFILE_APPLY: (
        "Ter perfil restrito no Chat: só recebe conversa nova de quem pode conversar com "
        "perfis restritos"
    ),
    RESTRICTED_PROFILES_CONTACT: (
        "Conversar com perfis restritos no Chat e adicioná-los a grupos e canais"
    ),
    MESSAGES_MODERATE: "Remover mensagens de outras pessoas em grupos e canais do Chat",
}

# Nenhuma permissao do Chat aceita escopo (modelo de dados da SPEC-022).
PERMISSION_ALLOWED_SCOPES: dict[str, tuple[str, ...]] = {code: () for code in PERMISSION_CATALOG}


@dataclass(frozen=True, slots=True)
class GrantedPermission:
    """Permissao efetiva do usuario, irrestrita ou condicional a um escopo."""

    code: str
    scope: str | None = None


@dataclass(frozen=True, slots=True)
class Principal:
    """Usuario autenticado e suas permissoes efetivas, resolvidas pela Auth API."""

    user_id: str | None
    permissions: tuple[GrantedPermission, ...]

    def has_unrestricted(self, code: str) -> bool:
        """Indica se o usuario possui a permissao sem restricao de escopo.

        As permissoes do Chat nao aceitam escopo; uma concessao condicional, se existir,
        nao autoriza a operacao (fail closed).
        """

        return any(
            permission.code == code and permission.scope is None
            for permission in self.permissions
        )
