"""Conteudo (texto simples e HTML) do e-mail unico do convite (ADR-026, TASK-AUTH-041).

Os textos seguem o Conteudo e Mensagens — E-mails do Convite revisado pela TASK-DOC-048, e o
layout segue a tela `EMAIL 01 · Primeiro acesso — Senha temporária` do Figma (`2208:7978`).
Onde o texto da tela difere do conteudo aprovado, vale o conteudo. O botao "Copiar senha" da
tela fica de fora: clientes de e-mail nao executam scripts, e a senha segue em texto
selecionavel (pendencia registrada no conteudo).

A senha aparece somente no bloco da senha, e todos os dados variaveis sao escapados no HTML.
"""

from __future__ import annotations

from auth_api.infrastructure.email_senders import email_layout as layout

INVITATION_EMAIL_SUBJECT = "Boas-vindas à Rede Andrade: seu acesso ao S.U.R.A."

INVITATION_EMAIL_IMAGES = (
    layout.LOGO,
    layout.ICON_CHECK,
    layout.ICON_DOWNLOAD,
    layout.ICON_SHIELD,
)

_TITLE = "Olá! Boas-vindas à Rede Andrade"
_INTRO = (
    "Criamos o seu acesso ao S.U.R.A., o sistema da Rede Andrade Hotéis que conecta as "
    "nossas equipes. Use os dados abaixo para entrar pela primeira vez."
)
_EMAIL_LABEL = "E-MAIL DE ACESSO"
_EMAIL_HELP = "Use este e-mail para entrar no aplicativo."
_PASSWORD_LABEL = "SENHA TEMPORÁRIA"
_PASSWORD_HELP = (
    "Ela vale por 24 horas e só até você criar a sua própria senha no primeiro acesso."
)
_DOWNLOAD_ACTION = "Baixar o aplicativo"
_DOWNLOAD_FALLBACK = (
    "O botão não funcionou? Copie e cole este link no navegador do seu celular:"
)
_STEPS_TITLE = "Como fazer o primeiro acesso"
_STEPS = (
    "Baixe e abra o aplicativo no seu celular.",
    "Entre com o seu e-mail e a senha temporária acima.",
    "Crie a sua nova senha.",
    "Complete os seus dados e pronto — é só começar!",
)
_RESEND_NOTE = (
    "Se você recebeu mais de um e-mail como este, use a senha do mais recente. Se a senha "
    "vencer, peça ao seu gestor ou a quem cuidou da sua contratação para reenviar o convite."
)
_SECURITY_NOTE = (
    "Por segurança, não compartilhe esta senha com ninguém. Se você não esperava este "
    "e-mail, pode ignorá-lo."
)
_FOOTER_NOTE = (
    "Este é um e-mail automático, por favor não responda. Em caso de dúvida, fale com o "
    "seu gestor ou com quem cuidou da sua contratação."
)


def render_invitation_email_text(
    *,
    email: str,
    temporary_password: str,
    app_download_url: str,
) -> str:
    """Monta a versao em texto simples do e-mail do convite."""
    steps = "\n".join(f"{number}. {step}" for number, step in enumerate(_STEPS, start=1))

    return (
        f"{layout.HEADER_BRAND} · {layout.HEADER_COMPANY}\n"
        "\n"
        f"{_TITLE}\n"
        "\n"
        f"{_INTRO}\n"
        "\n"
        f"{_EMAIL_LABEL}\n"
        f"{email}\n"
        f"{_EMAIL_HELP}\n"
        "\n"
        f"{_PASSWORD_LABEL}\n"
        f"{temporary_password}\n"
        f"{_PASSWORD_HELP}\n"
        "\n"
        f"{_DOWNLOAD_ACTION}: {app_download_url}\n"
        "\n"
        f"{_STEPS_TITLE}\n"
        f"{steps}\n"
        "\n"
        f"{_RESEND_NOTE}\n"
        "\n"
        f"{_SECURITY_NOTE}\n"
        "\n"
        "--\n"
        f"{layout.FOOTER_BRAND}\n"
        f"{_FOOTER_NOTE}\n"
    )


def render_invitation_email_html(
    *,
    email: str,
    temporary_password: str,
    app_download_url: str,
) -> str:
    """Monta a versao HTML (com estilos inline) do e-mail do convite."""
    card_rows = (
        layout.card_row(layout.label(_EMAIL_LABEL), gap=4)
        + layout.card_row(layout.email_value(email), gap=4)
        + layout.card_row(layout.confirmation_note(_EMAIL_HELP), gap=16)
        + layout.card_row(layout.card_divider(), gap=16)
        + layout.card_row(layout.label(_PASSWORD_LABEL), gap=8)
        + layout.card_row(
            layout.secret_box(temporary_password, font_size=28, letter_spacing="3px"), gap=8
        )
        + layout.card_row(layout.help_text(_PASSWORD_HELP))
    )
    body_rows = (
        layout.body_row(layout.title(_TITLE))
        + layout.body_row(layout.paragraph(_INTRO))
        + layout.body_row(layout.card(card_rows))
        + layout.body_row(layout.download_button(_DOWNLOAD_ACTION, app_download_url))
        + layout.body_row(layout.download_fallback(_DOWNLOAD_FALLBACK, app_download_url))
        + layout.body_row(layout.divider())
        + layout.body_row(layout.numbered_steps(_STEPS_TITLE, _STEPS))
        + layout.body_row(layout.help_text(_RESEND_NOTE))
        + layout.body_row(layout.security_notice(_SECURITY_NOTE), last=True)
    )

    return layout.render_page(
        title=INVITATION_EMAIL_SUBJECT,
        body_rows=body_rows,
        footer_note=_FOOTER_NOTE,
    )
