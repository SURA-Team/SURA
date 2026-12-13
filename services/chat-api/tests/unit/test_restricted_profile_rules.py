"""Regra do perfil restrito (SPEC-023, T016; pesquisa R7 e R8; ADR-045)."""

from __future__ import annotations

import itertools

import pytest

from chat_api.domain.permissions import (
    RESTRICTED_PROFILE_APPLY,
    RESTRICTED_PROFILES_CONTACT,
)
from chat_api.domain.restricted_profile import (
    ChatPermissionFlags,
    blocks_new_contact,
    can_authorize_continuation,
    records_continuation,
    restricted_for,
)

COMUM = ChatPermissionFlags(restricted=False, can_contact_restricted=False)
LIDERANCA = ChatPermissionFlags(restricted=False, can_contact_restricted=True)
RESTRITA = ChatPermissionFlags(restricted=True, can_contact_restricted=False)
RESTRITA_COM_CONTATO = ChatPermissionFlags(restricted=True, can_contact_restricted=True)
ALL = [COMUM, LIDERANCA, RESTRITA, RESTRITA_COM_CONTATO]


def test_flags_a_partir_dos_codigos_do_diretorio() -> None:
    assert ChatPermissionFlags.from_codes([]) == COMUM
    assert ChatPermissionFlags.from_codes([RESTRICTED_PROFILE_APPLY]) == RESTRITA
    assert ChatPermissionFlags.from_codes(
        ["chat.channels.create", RESTRICTED_PROFILE_APPLY, RESTRICTED_PROFILES_CONTACT]
    ) == RESTRITA_COM_CONTATO


@pytest.mark.parametrize(
    ("actor", "colleague", "blocked"),
    [
        (COMUM, RESTRITA, True),
        (LIDERANCA, RESTRITA, False),
        (COMUM, COMUM, False),
        # A pessoa restrita inicia conversa com quem nao e restrito (cenario 2.5).
        (RESTRITA, COMUM, False),
        # Duas restritas sem `contact`: vale a restricao de quem recebe (caso de borda).
        (RESTRITA, RESTRITA, True),
        # Restrita com as duas permissoes inicia e recebe de outra restrita.
        (RESTRITA_COM_CONTATO, RESTRITA, False),
        (RESTRITA, RESTRITA_COM_CONTATO, True),
    ],
)
def test_bloqueio_de_conversa_nova(
    actor: ChatPermissionFlags, colleague: ChatPermissionFlags, blocked: bool
) -> None:
    assert blocks_new_contact(actor, colleague) is blocked


@pytest.mark.parametrize(
    ("writer", "counterpart", "authorized"),
    list(itertools.product(ALL, ALL, [False, True])),
)
def test_restrito_para_quem_escreve(
    writer: ChatPermissionFlags, counterpart: ChatPermissionFlags, authorized: bool
) -> None:
    expected = (
        counterpart.restricted and not writer.can_contact_restricted and not authorized
    )

    assert (
        restricted_for(writer, counterpart, counterpart_authorized_continuation=authorized)
        is expected
    )


def test_autorizacao_libera_quem_nao_tem_a_permissao() -> None:
    assert restricted_for(COMUM, RESTRITA, counterpart_authorized_continuation=False)
    assert not restricted_for(COMUM, RESTRITA, counterpart_authorized_continuation=True)


@pytest.mark.parametrize(
    ("viewer", "counterpart", "authorized", "expected"),
    [
        (RESTRITA, COMUM, False, True),
        # Ja autorizou.
        (RESTRITA, COMUM, True, False),
        # O outro lado ja tem a permissao: nao ha o que autorizar.
        (RESTRITA, LIDERANCA, False, False),
        # So a pessoa restrita autoriza.
        (COMUM, RESTRITA, False, False),
        (LIDERANCA, COMUM, False, False),
        (RESTRITA_COM_CONTATO, RESTRITA, False, True),
    ],
)
def test_pode_autorizar_a_continuacao(
    viewer: ChatPermissionFlags,
    counterpart: ChatPermissionFlags,
    authorized: bool,
    expected: bool,
) -> None:
    assert (
        can_authorize_continuation(
            viewer, counterpart, viewer_authorized_continuation=authorized
        )
        is expected
    )


def test_registra_a_autorizacao_so_para_a_pessoa_restrita_e_uma_vez() -> None:
    assert records_continuation(RESTRITA, already_authorized=False) is True
    assert records_continuation(RESTRITA, already_authorized=True) is False
    assert records_continuation(COMUM, already_authorized=False) is False
    assert records_continuation(LIDERANCA, already_authorized=False) is False
