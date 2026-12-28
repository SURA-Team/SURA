"""Conteudo (texto simples e HTML) do e-mail de aviso de bloqueio do login (SPEC-003, FR-016).

O e-mail precisa conter o aviso do bloqueio e a orientacao para redefinir a senha, e nao
pode conter senha, token nem codigo de recuperacao. O texto e o do frame
"EMAIL 03 · Bloqueio de login — Senha errada várias vezes", entregue pela UX/UI (Bee) em
2026-12-09 na pagina MODULO DE AUTENTICAÇÃO E ACESSOS do Figma (T021).
"""

from __future__ import annotations

from auth_api.infrastructure.email_senders import email_layout as layout

LOGIN_LOCKOUT_EMAIL_SUBJECT = "Seu acesso ao S.U.R.A. foi bloqueado por 5 minutos"
LOGIN_LOCKOUT_EMAIL_IMAGES = (layout.LOGO, layout.ICON_SHIELD)

_TITLE = "Acesso bloqueado"
_INTRO = (
    "A senha do seu acesso ao S.U.R.A. foi digitada errada várias vezes seguidas. "
    "Por segurança, bloqueamos a entrada na sua conta por 5 minutos."
)
_STEPS_LABEL = "COMO VOLTAR A ENTRAR"
_STEPS = (
    "1. Espere 5 minutos e tente entrar de novo.",
    ('2. Ou redefina a senha no aplicativo, em "Esqueci minha senha". Quando a nova senha '
    "for criada, o bloqueio acaba na hora."),
)
_SECURITY_NOTE = (
    "Se não foi você quem tentou entrar, alguém pode estar tentando acessar a sua conta. "
    'Recomendamos redefinir a senha no aplicativo, em "Esqueci minha senha".'
)
_FOOTER_NOTE = "Este é um e-mail automático, por favor não responda."


def render_login_lockout_email_text() -> str:
    """Monta a versao em texto simples do aviso de bloqueio."""
    steps = "\n".join(_STEPS)
    return (
        f"{layout.HEADER_BRAND} · {layout.HEADER_COMPANY}\n"
        "\n"
        f"{_TITLE}\n"
        "\n"
        f"{_INTRO}\n"
        "\n"
        f"{_STEPS_LABEL}\n"
        f"{steps}\n"
        "\n"
        f"{_SECURITY_NOTE}\n"
        "\n"
        "--\n"
        f"{layout.FOOTER_BRAND}\n"
        f"{_FOOTER_NOTE}\n"
    )


def render_login_lockout_email_html() -> str:
    """Monta a versao HTML (com estilos inline) do aviso de bloqueio."""
    first_step, last_step = _STEPS
    card_rows = (
        layout.card_row(layout.label(_STEPS_LABEL), gap=12)
        + layout.card_row(layout.paragraph(first_step), gap=8)
        + layout.card_row(layout.paragraph(last_step))
    )
    body_rows = (
        layout.body_row(layout.title(_TITLE))
        + layout.body_row(layout.paragraph(_INTRO))
        + layout.body_row(layout.card(card_rows))
        + layout.body_row(layout.security_notice(_SECURITY_NOTE), last=True)
    )

    return layout.render_page(
        title=LOGIN_LOCKOUT_EMAIL_SUBJECT,
        body_rows=body_rows,
        footer_note=_FOOTER_NOTE,
    )
