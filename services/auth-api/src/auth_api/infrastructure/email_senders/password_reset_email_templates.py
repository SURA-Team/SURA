"""Conteudo (texto simples e HTML) do e-mail de redefinicao de senha.

As cores abaixo replicam os tokens de marca usados pelo frontend
(apps/web/src/styles/tokens/colors.css) para preservar a identidade visual SURA
mesmo em clientes de e-mail que ignoram CSS externo, variaveis ou temas.
"""

from __future__ import annotations

from html import escape

_FONT_STACK = "Arial, Helvetica, sans-serif"
_COLOR_BRAND_NAVY = "#1a1265"
_COLOR_BRAND_PURPLE = "#3a34a0"
_COLOR_BRAND_PRIMARY = "#5e5ad9"
_COLOR_TEXT = "#131927"
_COLOR_TEXT_SOFT = "#4d5461"
_COLOR_TEXT_MUTED = "#9ea2ae"
_COLOR_SURFACE = "#f1f0ff"
_COLOR_FOOTER_BG = "#f9fafb"
_COLOR_WHITE = "#ffffff"


def render_password_reset_email_text(*, reset_link: str) -> str:
    """Monta a versao em texto simples do e-mail de redefinicao de senha."""
    return (
        "SURA - Redefinicao de senha\n"
        "\n"
        "Recebemos uma solicitacao para redefinir a senha da sua conta SURA.\n"
        "\n"
        "Para continuar, acesse o link abaixo e escolha uma nova senha:\n"
        f"{reset_link}\n"
        "\n"
        "Este link expira em 30 minutos e deixa de funcionar apos o primeiro uso.\n"
        "\n"
        "Se voce nao solicitou esta redefinicao, ignore esta mensagem - "
        "sua senha atual continua valida.\n"
        "\n"
        "--\n"
        "Equipe SURA\n"
        "Este e um e-mail automatico, por favor nao responda.\n"
    )


def render_password_reset_email_html(*, reset_link: str) -> str:
    """Monta a versao HTML (com estilos inline) do e-mail de redefinicao de senha."""
    safe_link = escape(reset_link, quote=True)

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Redefinicao de senha - SURA</title>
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
                <h1 style="margin:0 0 16px;font-family:{_FONT_STACK};font-size:22px;line-height:28px;font-weight:700;color:{_COLOR_BRAND_PURPLE};text-align:center;">Redefinicao de senha</h1>
                <p style="margin:0 0 16px;font-family:{_FONT_STACK};font-size:15px;line-height:22px;color:{_COLOR_TEXT};">Recebemos uma solicitacao para redefinir a senha da sua conta SURA. Clique no botao abaixo para escolher uma nova senha.</p>
                <table role="presentation" cellpadding="0" cellspacing="0" align="center" style="margin:8px auto 24px;">
                  <tr>
                    <td style="border-radius:12px;background-color:{_COLOR_BRAND_PRIMARY};">
                      <a href="{safe_link}" style="display:inline-block;padding:14px 28px;font-family:{_FONT_STACK};font-size:15px;line-height:20px;font-weight:700;color:{_COLOR_WHITE};text-decoration:none;border-radius:12px;">Redefinir senha</a>
                    </td>
                  </tr>
                </table>
                <p style="margin:0 0 16px;font-family:{_FONT_STACK};font-size:13px;line-height:20px;color:{_COLOR_TEXT_SOFT};">Se o botao nao funcionar, copie e cole este link no seu navegador:<br><a href="{safe_link}" style="color:{_COLOR_BRAND_PURPLE};word-break:break-all;">{safe_link}</a></p>
                <p style="margin:0 0 16px;font-family:{_FONT_STACK};font-size:13px;line-height:20px;color:{_COLOR_TEXT_SOFT};">Este link expira em <strong style="color:{_COLOR_TEXT};">30 minutos</strong> e deixa de funcionar apos o primeiro uso.</p>
                <p style="margin:0;font-family:{_FONT_STACK};font-size:13px;line-height:20px;color:{_COLOR_TEXT_SOFT};">Se voce nao solicitou esta redefinicao, ignore este e-mail - sua senha atual continua valida.</p>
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
