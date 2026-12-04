"""Conteudo (texto simples e HTML) do e-mail de aviso de bloqueio do login (SPEC-003, FR-016).

O e-mail precisa conter o aviso do bloqueio e a orientacao para redefinir a senha, e nao
pode conter senha, token nem codigo de recuperacao. A redacao e da UX/UI (secao "Telas e
estados" da spec); ate ela chegar, o texto abaixo e provisorio, e a T021 o substitui.
"""

from __future__ import annotations

from auth_api.infrastructure.email_senders import email_layout as layout

# TEXTO PROVISÓRIO: aguardando a UX/UI (SPEC-003, T021)
LOGIN_LOCKOUT_EMAIL_SUBJECT = "Seu acesso ao S.U.R.A. foi bloqueado temporariamente"
LOGIN_LOCKOUT_EMAIL_IMAGES = (layout.LOGO, layout.ICON_SHIELD)

# TEXTO PROVISÓRIO: aguardando a UX/UI (SPEC-003, T021)
_TITLE = "Acesso bloqueado temporariamente"
_INTRO = (
    "Houve várias tentativas seguidas de entrar no S.U.R.A. com o seu e-mail e uma senha "
    "incorreta. Por segurança, o acesso foi bloqueado por alguns minutos."
)
_GUIDANCE = (
    "Se foi você, espere alguns minutos e tente de novo. Se não lembra a senha, ou se não "
    'foi você, redefina a senha pela opção "Esqueci minha senha" do aplicativo: a '
    "redefinição desbloqueia o acesso na hora."
)
_SECURITY_NOTE = (
    "O S.U.R.A. nunca pede a sua senha por e-mail. Se você não reconhece estas tentativas, "
    "redefina a senha o quanto antes."
)
_FOOTER_NOTE = "Este é um e-mail automático, por favor não responda."


def render_login_lockout_email_text() -> str:
    """Monta a versao em texto simples do aviso de bloqueio."""
    return (
        f"{layout.HEADER_BRAND} · {layout.HEADER_COMPANY}\n"
        "\n"
        f"{_TITLE}\n"
        "\n"
        f"{_INTRO}\n"
        "\n"
        f"{_GUIDANCE}\n"
        "\n"
        f"{_SECURITY_NOTE}\n"
        "\n"
        "--\n"
        f"{layout.FOOTER_BRAND}\n"
        f"{_FOOTER_NOTE}\n"
    )


def render_login_lockout_email_html() -> str:
    """Monta a versao HTML (com estilos inline) do aviso de bloqueio."""
    body_rows = (
        layout.body_row(layout.title(_TITLE))
        + layout.body_row(layout.paragraph(_INTRO))
        + layout.body_row(layout.paragraph(_GUIDANCE))
        + layout.body_row(layout.security_notice(_SECURITY_NOTE), last=True)
    )

    return layout.render_page(
        title=LOGIN_LOCKOUT_EMAIL_SUBJECT,
        body_rows=body_rows,
        footer_note=_FOOTER_NOTE,
    )
