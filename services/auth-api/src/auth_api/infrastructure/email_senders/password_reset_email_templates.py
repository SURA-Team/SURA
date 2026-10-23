"""Conteudo (texto simples e HTML) do e-mail do codigo de redefinicao de senha (ADR-014).

Textos e layout seguem o frame `EMAIL 02 · Recuperação de senha — Código de seis dígitos`
(`2506:4735`) do Figma, que e a unica fonte do conteudo deste e-mail ate existir um documento
de conteudo proprio (TASK-UX-017). O botao "Copiar código" do frame fica de fora: clientes de
e-mail nao executam scripts, e o codigo segue em texto selecionavel.
"""

from __future__ import annotations

from auth_api.infrastructure.email_senders import email_layout as layout

PASSWORD_RESET_EMAIL_SUBJECT = "Seu código para redefinir a senha do S.U.R.A."
PASSWORD_RESET_EMAIL_IMAGES = (layout.LOGO, layout.ICON_SHIELD)

_TITLE = "Redefina a sua senha"
_INTRO = (
    "Recebemos um pedido para redefinir a senha do seu acesso ao S.U.R.A. Digite o código "
    "abaixo no aplicativo para continuar."
)
_CODE_LABEL = "SEU CÓDIGO DE VERIFICAÇÃO"
_VALIDITY = "Válido por 10 minutos."
_LATEST_CODE = (
    "Se você pedir um novo código, o anterior deixa de valer. Vale sempre o código mais recente."
)
_SECURITY_NOTE = (
    "Por segurança, não compartilhe este código com ninguém. Se você não pediu a redefinição "
    "de senha, ignore este e-mail."
)
_FOOTER_NOTE = "Este é um e-mail automático, por favor não responda."


def render_password_reset_email_text(*, code: str) -> str:
    """Monta a versao em texto simples do e-mail com o codigo (ADR-014)."""
    return (
        f"{layout.HEADER_BRAND} · {layout.HEADER_COMPANY}\n"
        "\n"
        f"{_TITLE}\n"
        "\n"
        f"{_INTRO}\n"
        "\n"
        f"{_CODE_LABEL}\n"
        f"{code}\n"
        "\n"
        f"{_VALIDITY}\n"
        f"{_LATEST_CODE}\n"
        "\n"
        f"{_SECURITY_NOTE}\n"
        "\n"
        "--\n"
        f"{layout.FOOTER_BRAND}\n"
        f"{_FOOTER_NOTE}\n"
    )


def render_password_reset_email_html(*, code: str) -> str:
    """Monta a versao HTML (com estilos inline) do e-mail com o codigo (ADR-014)."""
    card_rows = (
        layout.card_row(layout.label(_CODE_LABEL), gap=8)
        + layout.card_row(layout.secret_box(code, font_size=40, letter_spacing="0.16em"), gap=8)
        + layout.card_row(layout.help_text(_VALIDITY), gap=8)
        + layout.card_row(layout.help_text(_LATEST_CODE))
    )
    body_rows = (
        layout.body_row(layout.title(_TITLE))
        + layout.body_row(layout.paragraph(_INTRO))
        + layout.body_row(layout.card(card_rows))
        + layout.body_row(layout.security_notice(_SECURITY_NOTE), last=True)
    )

    return layout.render_page(
        title=PASSWORD_RESET_EMAIL_SUBJECT,
        body_rows=body_rows,
        footer_note=_FOOTER_NOTE,
    )
