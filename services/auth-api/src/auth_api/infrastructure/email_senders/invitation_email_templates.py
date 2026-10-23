"""Conteudo (texto simples e HTML) do e-mail unico do convite (ADR-026, TASK-AUTH-041).

Os textos seguem o Conteudo e Mensagens — E-mails do Convite revisado pela TASK-DOC-048, e
a ordem dos blocos segue a tela `EMAIL 01 · Primeiro acesso — Senha temporária` do Figma
(`2145:1064`). Cores e estrutura sao as do e-mail de redefinicao de senha.

A senha aparece somente no bloco da senha, e todos os dados variaveis sao escapados no HTML.
"""

from __future__ import annotations

from html import escape

from auth_api.infrastructure.email_senders.password_reset_email_templates import (
    _COLOR_BRAND_NAVY,
    _COLOR_BRAND_PRIMARY,
    _COLOR_BRAND_PURPLE,
    _COLOR_FOOTER_BG,
    _COLOR_SURFACE,
    _COLOR_TEXT,
    _COLOR_TEXT_MUTED,
    _COLOR_TEXT_SOFT,
    _COLOR_WHITE,
    _FONT_STACK,
)

INVITATION_EMAIL_SUBJECT = "Boas-vindas à Rede Andrade: seu acesso ao S.U.R.A."

_HEADER_BRAND = "S.U.R.A."
_HEADER_COMPANY = "Rede Andrade Hotéis"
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
_FOOTER_BRAND = "S.U.R.A. · Rede Andrade Hotéis"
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
        f"{_HEADER_BRAND} · {_HEADER_COMPANY}\n"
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
        f"{_FOOTER_BRAND}\n"
        f"{_FOOTER_NOTE}\n"
    )


def render_invitation_email_html(
    *,
    email: str,
    temporary_password: str,
    app_download_url: str,
) -> str:
    """Monta a versao HTML (com estilos inline) do e-mail do convite."""
    safe_email = escape(email, quote=True)
    safe_password = escape(temporary_password, quote=True)
    safe_url = escape(app_download_url, quote=True)
    label_style = (
        f"margin:0 0 6px;font-family:{_FONT_STACK};font-size:12px;line-height:16px;"
        f"font-weight:700;letter-spacing:0.08em;color:{_COLOR_TEXT_SOFT};"
    )
    help_style = (
        f"margin:6px 0 20px;font-family:{_FONT_STACK};font-size:13px;line-height:20px;"
        f"color:{_COLOR_TEXT_SOFT};"
    )
    text_style = (
        f"margin:0 0 16px;font-family:{_FONT_STACK};font-size:13px;line-height:20px;"
        f"color:{_COLOR_TEXT_SOFT};"
    )
    steps = "".join(
        f'<li style="margin:0 0 6px;">{escape(step)}</li>' for step in _STEPS
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{escape(INVITATION_EMAIL_SUBJECT)}</title>
  </head>
  <body style="margin:0;padding:0;background-color:{_COLOR_SURFACE};">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:{_COLOR_SURFACE};">
      <tr>
        <td align="center" style="padding:32px 16px;">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background-color:{_COLOR_WHITE};border-radius:16px;border:2px solid {_COLOR_BRAND_NAVY};">
            <tr>
              <td style="padding:24px 32px;background-color:{_COLOR_BRAND_NAVY};border-radius:16px 16px 0 0;text-align:center;">
                <span style="font-family:{_FONT_STACK};font-size:22px;font-weight:700;letter-spacing:0.12em;color:{_COLOR_WHITE};">{escape(_HEADER_BRAND)}</span>
                <span style="font-family:{_FONT_STACK};font-size:14px;color:{_COLOR_WHITE};"> · {escape(_HEADER_COMPANY)}</span>
              </td>
            </tr>
            <tr>
              <td style="padding:32px;">
                <h1 style="margin:0 0 16px;font-family:{_FONT_STACK};font-size:22px;line-height:28px;font-weight:700;color:{_COLOR_BRAND_PURPLE};text-align:center;">{escape(_TITLE)}</h1>
                <p style="margin:0 0 24px;font-family:{_FONT_STACK};font-size:15px;line-height:22px;color:{_COLOR_TEXT};">{escape(_INTRO)}</p>
                <p style="{label_style}">{escape(_EMAIL_LABEL)}</p>
                <p style="margin:0;padding:12px 14px;font-family:{_FONT_STACK};font-size:15px;line-height:22px;color:{_COLOR_TEXT};background-color:{_COLOR_SURFACE};border-radius:12px;word-break:break-all;">{safe_email}</p>
                <p style="{help_style}">{escape(_EMAIL_HELP)}</p>
                <p style="{label_style}">{escape(_PASSWORD_LABEL)}</p>
                <p style="margin:0;padding:14px;font-family:'Courier New',monospace;font-size:20px;letter-spacing:0.08em;text-align:center;color:{_COLOR_BRAND_NAVY};background-color:{_COLOR_SURFACE};border-radius:12px;">{safe_password}</p>
                <p style="{help_style}">{escape(_PASSWORD_HELP)}</p>
                <table role="presentation" cellpadding="0" cellspacing="0" align="center" style="margin:8px auto 16px;">
                  <tr>
                    <td style="border-radius:12px;background-color:{_COLOR_BRAND_PRIMARY};">
                      <a href="{safe_url}" style="display:inline-block;padding:14px 28px;font-family:{_FONT_STACK};font-size:16px;line-height:20px;font-weight:700;color:{_COLOR_WHITE};text-decoration:none;">{escape(_DOWNLOAD_ACTION)}</a>
                    </td>
                  </tr>
                </table>
                <p style="{text_style}">{escape(_DOWNLOAD_FALLBACK)}<br><a href="{safe_url}" style="color:{_COLOR_BRAND_PURPLE};word-break:break-all;">{safe_url}</a></p>
                <h2 style="margin:24px 0 12px;font-family:{_FONT_STACK};font-size:16px;line-height:22px;font-weight:700;color:{_COLOR_TEXT};">{escape(_STEPS_TITLE)}</h2>
                <ol style="margin:0 0 24px;padding-left:20px;font-family:{_FONT_STACK};font-size:14px;line-height:20px;color:{_COLOR_TEXT};">{steps}</ol>
                <p style="{text_style}">{escape(_RESEND_NOTE)}</p>
                <p style="margin:0;font-family:{_FONT_STACK};font-size:13px;line-height:20px;color:{_COLOR_TEXT_SOFT};">{escape(_SECURITY_NOTE)}</p>
              </td>
            </tr>
            <tr>
              <td style="padding:20px 32px;background-color:{_COLOR_FOOTER_BG};border-radius:0 0 16px 16px;text-align:center;">
                <p style="margin:0 0 6px;font-family:{_FONT_STACK};font-size:12px;line-height:18px;font-weight:700;color:{_COLOR_TEXT_MUTED};">{escape(_FOOTER_BRAND)}</p>
                <p style="margin:0;font-family:{_FONT_STACK};font-size:12px;line-height:18px;color:{_COLOR_TEXT_MUTED};">{escape(_FOOTER_NOTE)}</p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""
