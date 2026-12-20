"""Conteudo (texto simples e HTML) do e-mail da reativacao (ADR-056, item 3, SPEC-016).

Os textos sao os da secao "E-mail da reativacao" do `spec.md` da SPEC-016, e o layout e o do
e-mail do convite, sem frame proprio. O e-mail nao fala em convite, nao informa o novo vinculo
nem quem reativou e nao tem o passo do autocadastro, que so falta a quem foi inativado antes de
conclui-lo. O botao "Copiar senha" fica de fora pelo mesmo motivo do e-mail do convite.

A senha aparece somente no bloco da senha, e todos os dados variaveis sao escapados no HTML.
"""

from __future__ import annotations

from auth_api.infrastructure.email_senders import email_layout as layout

REACTIVATION_EMAIL_SUBJECT = "Seu acesso ao S.U.R.A. foi reativado"

REACTIVATION_EMAIL_IMAGES = (
    layout.LOGO,
    layout.ICON_CHECK,
    layout.ICON_DOWNLOAD,
    layout.ICON_SHIELD,
)

_TITLE = "Olá! Seu acesso foi reativado"
_INTRO = (
    "O seu acesso ao S.U.R.A., o sistema da Rede Andrade Hotéis que conecta as nossas "
    "equipes, foi reativado. Use os dados abaixo para entrar de novo."
)
_EMAIL_LABEL = "E-MAIL DE ACESSO"
_EMAIL_HELP = "Use este e-mail para entrar no aplicativo."
_PASSWORD_LABEL = "SENHA TEMPORÁRIA"
_PASSWORD_HELP = (
    "Ela vale por 24 horas e só até você criar a sua nova senha. A senha que você usava "
    "antes não vale mais."
)
_DOWNLOAD_ACTION = "Baixar o aplicativo"
_DOWNLOAD_FALLBACK = (
    "O botão não funcionou? Copie e cole este link no navegador do seu celular:"
)
_STEPS_TITLE = "Como voltar a entrar"
_STEPS = (
    "Abra o aplicativo no seu celular. Se ele não estiver instalado, baixe pelo botão acima.",
    "Entre com o seu e-mail e a senha temporária acima.",
    "Crie a sua nova senha e pronto — é só começar!",
)
_EXPIRED_NOTE = (
    'Se a senha temporária vencer, toque em "Esqueci minha senha" na tela de entrada para '
    "criar uma nova."
)
_SECURITY_NOTE = (
    "Por segurança, não compartilhe esta senha com ninguém. Se você não esperava este "
    "e-mail, pode ignorá-lo."
)
_FOOTER_NOTE = (
    "Este é um e-mail automático, por favor não responda. Em caso de dúvida, fale com o "
    "seu gestor ou com quem cuidou da sua contratação."
)


def render_reactivation_email_text(
    *,
    email: str,
    temporary_password: str,
    app_download_url: str,
) -> str:
    """Monta a versao em texto simples do e-mail da reativacao."""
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
        f"{_EXPIRED_NOTE}\n"
        "\n"
        f"{_SECURITY_NOTE}\n"
        "\n"
        "--\n"
        f"{layout.FOOTER_BRAND}\n"
        f"{_FOOTER_NOTE}\n"
    )


def render_reactivation_email_html(
    *,
    email: str,
    temporary_password: str,
    app_download_url: str,
) -> str:
    """Monta a versao HTML (com estilos inline) do e-mail da reativacao."""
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
        + layout.body_row(layout.help_text(_EXPIRED_NOTE))
        + layout.body_row(layout.security_notice(_SECURITY_NOTE), last=True)
    )

    return layout.render_page(
        title=REACTIVATION_EMAIL_SUBJECT,
        body_rows=body_rows,
        footer_note=_FOOTER_NOTE,
    )
