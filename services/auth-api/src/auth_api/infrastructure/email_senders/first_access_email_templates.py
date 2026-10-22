"""Conteudo (texto simples e HTML) do e-mail de primeiro acesso (ADR-026, TASK-AUTH-037).

Mesmas cores e estrutura do e-mail de redefinicao de senha.
"""

from __future__ import annotations

from html import escape

from auth_api.infrastructure.email_senders.password_reset_email_templates import (
    _COLOR_BRAND_NAVY,
    _COLOR_BRAND_PURPLE,
    _COLOR_FOOTER_BG,
    _COLOR_SURFACE,
    _COLOR_TEXT,
    _COLOR_TEXT_MUTED,
    _COLOR_TEXT_SOFT,
    _COLOR_WHITE,
    _FONT_STACK,
)


def render_first_access_email_text(*, temporary_password: str) -> str:
    """Monta a versao em texto simples do e-mail de primeiro acesso."""
    return (
        "SURA - Primeiro acesso\n"
        "\n"
        "Voce foi convidado para o SURA. Para o primeiro acesso, entre no aplicativo com\n"
        "o seu e-mail e esta senha temporaria:\n"
        "\n"
        f"{temporary_password}\n"
        "\n"
        "Ela vale por 24 horas a partir do envio deste e-mail. No primeiro acesso, o\n"
        "aplicativo vai pedir que voce crie a sua propria senha.\n"
        "\n"
        "Se a senha vencer, peca um novo convite ao seu gestor ou a quem cuidou da sua\n"
        "contratacao.\n"
        "\n"
        "--\n"
        "Equipe SURA\n"
        "Este e um e-mail automatico, por favor nao responda.\n"
    )


def render_first_access_email_html(*, temporary_password: str) -> str:
    """Monta a versao HTML (com estilos inline) do e-mail de primeiro acesso."""
    safe_password = escape(temporary_password, quote=True)

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Primeiro acesso - SURA</title>
  </head>
  <body style="margin:0;padding:0;background-color:{_COLOR_SURFACE};">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:{_COLOR_SURFACE};">
      <tr>
        <td align="center" style="padding:32px 16px;">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:480px;background-color:{_COLOR_WHITE};border-radius:16px;border:2px solid {_COLOR_BRAND_NAVY};">
            <tr>
              <td style="padding:28px 32px;background-color:{_COLOR_BRAND_NAVY};border-radius:16px 16px 0 0;text-align:center;">
                <span style="font-family:{_FONT_STACK};font-size:22px;font-weight:700;letter-spacing:0.12em;color:{_COLOR_WHITE};">SURA</span>
              </td>
            </tr>
            <tr>
              <td style="padding:32px;">
                <h1 style="margin:0 0 16px;font-family:{_FONT_STACK};font-size:22px;line-height:28px;font-weight:700;color:{_COLOR_BRAND_PURPLE};text-align:center;">Primeiro acesso</h1>
                <p style="margin:0 0 16px;font-family:{_FONT_STACK};font-size:15px;line-height:22px;color:{_COLOR_TEXT};">Voce foi convidado para o SURA. Para o primeiro acesso, entre no aplicativo com o seu e-mail e esta senha temporaria:</p>
                <p style="margin:8px 0 24px;padding:14px;font-family:'Courier New',monospace;font-size:20px;letter-spacing:0.08em;text-align:center;color:{_COLOR_BRAND_NAVY};background-color:{_COLOR_SURFACE};border-radius:12px;">{safe_password}</p>
                <p style="margin:0 0 16px;font-family:{_FONT_STACK};font-size:13px;line-height:20px;color:{_COLOR_TEXT_SOFT};">Ela vale por <strong style="color:{_COLOR_TEXT};">24 horas</strong> a partir do envio deste e-mail. No primeiro acesso, o aplicativo vai pedir que voce crie a sua propria senha.</p>
                <p style="margin:0;font-family:{_FONT_STACK};font-size:13px;line-height:20px;color:{_COLOR_TEXT_SOFT};">Se a senha vencer, peca um novo convite ao seu gestor ou a quem cuidou da sua contratacao.</p>
              </td>
            </tr>
            <tr>
              <td style="padding:20px 32px;background-color:{_COLOR_FOOTER_BG};border-radius:0 0 16px 16px;text-align:center;">
                <p style="margin:0;font-family:{_FONT_STACK};font-size:12px;line-height:18px;color:{_COLOR_TEXT_MUTED};">Equipe SURA - Este e um e-mail automatico, por favor nao responda.</p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""
