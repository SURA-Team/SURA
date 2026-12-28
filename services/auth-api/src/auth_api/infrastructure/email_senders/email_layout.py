"""Layout HTML comum aos e-mails do auth-api, conforme os frames de e-mail do Figma.

Os valores replicam os frames `EMAIL 01 · Primeiro acesso — Senha temporária` (`2208:7978`) e
`EMAIL 02 · Recuperação de senha — Código de seis dígitos` (`2506:4735`) do arquivo WIREFRAME.
Tudo vai em estilos inline e tabelas, porque os clientes de e-mail ignoram CSS externo,
variaveis e flex. O logo e os icones seguem como imagens inline (CID), ja que SVG e imagens
hospedadas nao funcionam em todos os clientes e o SURA ainda nao tem dominio publico.
"""

from __future__ import annotations

from dataclasses import dataclass
from email.message import EmailMessage
from html import escape
from importlib import resources

FONT_STACK = "Inter, 'Segoe UI', Roboto, Arial, Helvetica, sans-serif"
BRAND_FONT_STACK = "Montserrat, 'Segoe UI', Arial, Helvetica, sans-serif"

COLOR_PAGE = "#fdfbf5"
COLOR_WHITE = "#ffffff"
COLOR_BORDER = "#e5e7ea"
COLOR_BRAND_NAVY = "#1a1265"
COLOR_BRAND_LAVENDER = "#c7bfff"
COLOR_PRIMARY = "#4a45c0"
COLOR_TITLE = "#131927"
COLOR_TEXT = "#212936"
COLOR_TEXT_MUTED = "#6d717f"
COLOR_CARD = "#f1f0ff"
COLOR_CARD_BORDER = "#deddfe"
COLOR_SUCCESS = "#256533"
COLOR_WARNING_BG = "#fff7e6"
COLOR_WARNING_BORDER = "#f0d9a6"
COLOR_WARNING_TEXT = "#8c5e00"

HEADER_BRAND = "S.U.R.A."
HEADER_COMPANY = "Rede Andrade Hotéis"
FOOTER_BRAND = "S.U.R.A. · Rede Andrade Hotéis"


@dataclass(frozen=True)
class InlineImage:
    """Imagem anexada ao HTML e referenciada por `cid:` no corpo."""

    cid: str
    filename: str

    @property
    def src(self) -> str:
        return f"cid:{self.cid}"


LOGO = InlineImage(cid="logo-sura@sura", filename="logo-sura.png")
ICON_CHECK = InlineImage(cid="icone-confirmacao@sura", filename="icone-confirmacao.png")
ICON_DOWNLOAD = InlineImage(cid="icone-download@sura", filename="icone-download.png")
ICON_SHIELD = InlineImage(cid="icone-seguranca@sura", filename="icone-seguranca.png")



def build_message(
    *,
    subject: str,
    sender: str,
    recipient: str,
    text: str,
    html: str,
    images: tuple[InlineImage, ...],
) -> EmailMessage:
    """Monta a mensagem `multipart/alternative` com texto simples e HTML com imagens inline."""
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(text)
    message.add_alternative(html, subtype="html")

    html_part = message.get_payload()[1]
    assets = resources.files(__package__).joinpath("assets")
    for image in images:
        html_part.add_related(
            assets.joinpath(image.filename).read_bytes(),
            maintype="image",
            subtype="png",
            cid=f"<{image.cid}>",
            disposition="inline",
            filename=image.filename,
        )

    return message


def render_page(*, title: str, body_rows: str, footer_note: str) -> str:
    """Envolve o corpo no fundo, no cartao, no cabecalho e no rodape dos frames."""
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="color-scheme" content="light">
    <title>{escape(title)}</title>
  </head>
  <body style="margin:0;padding:0;background-color:{COLOR_PAGE};">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:{COLOR_PAGE};">
      <tr>
        <td align="center" style="padding:32px 16px;">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background-color:{COLOR_WHITE};border:1px solid {COLOR_BORDER};border-radius:20px;border-collapse:separate;overflow:hidden;">
            <tr>
              <td style="padding:28px 32px;background-color:{COLOR_BRAND_NAVY};border-radius:20px 20px 0 0;">
                <table role="presentation" cellpadding="0" cellspacing="0">
                  <tr>
                    <td width="46" style="width:46px;padding:0 16px 0 0;vertical-align:middle;">
                      <img src="{LOGO.src}" width="46" height="46" alt="" style="display:block;width:46px;height:46px;border:0;">
                    </td>
                    <td style="vertical-align:middle;">
                      <p style="margin:0;font-family:{BRAND_FONT_STACK};font-size:26px;line-height:32px;font-weight:700;color:{COLOR_WHITE};">{escape(HEADER_BRAND)}</p>
                      <p style="margin:2px 0 0;font-family:{BRAND_FONT_STACK};font-size:15px;line-height:19px;color:{COLOR_BRAND_LAVENDER};">{escape(HEADER_COMPANY)}</p>
                    </td>
                  </tr>
                </table>
              </td>
            </tr>
            <tr>
              <td style="padding:32px;">
                <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
{body_rows}
                </table>
              </td>
            </tr>
            <tr>
              <td style="padding:24px;background-color:{COLOR_CARD};border-radius:0 0 20px 20px;text-align:center;">
                <p style="margin:0 0 6px;font-family:{FONT_STACK};font-size:13px;line-height:18px;font-weight:600;color:{COLOR_BRAND_NAVY};">{escape(FOOTER_BRAND)}</p>
                <p style="margin:0;font-family:{FONT_STACK};font-size:12px;line-height:17px;color:{COLOR_TEXT_MUTED};">{escape(footer_note)}</p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""


def body_row(content: str, *, last: bool = False) -> str:
    """Uma linha do corpo, com o espacamento de 24px entre blocos do frame."""
    padding = "0" if last else "0 0 24px"
    return f'                  <tr><td style="padding:{padding};">{content}</td></tr>\n'


def title(text: str) -> str:
    return (
        f'<h1 style="margin:0;font-family:{FONT_STACK};font-size:26px;line-height:32px;'
        f'font-weight:700;color:{COLOR_TITLE};">{escape(text)}</h1>'
    )


def paragraph(text: str) -> str:
    return (
        f'<p style="margin:0;font-family:{FONT_STACK};font-size:15px;line-height:22px;'
        f'color:{COLOR_TEXT};">{escape(text)}</p>'
    )


def label(text: str) -> str:
    """Rotulo em caixa alta dos campos do card."""
    return (
        f'<p style="margin:0;font-family:{FONT_STACK};font-size:11px;line-height:14px;'
        f'font-weight:600;letter-spacing:0.02em;color:{COLOR_TEXT_MUTED};">{escape(text)}</p>'
    )


def help_text(text: str) -> str:
    """Texto de apoio cinza, abaixo de um campo."""
    return (
        f'<p style="margin:0;font-family:{FONT_STACK};font-size:13px;line-height:18px;'
        f'color:{COLOR_TEXT_MUTED};">{escape(text)}</p>'
    )


def card_row(content: str, *, gap: int = 0) -> str:
    """Uma linha do card, com `gap` px abaixo dela."""
    return f'<tr><td style="padding:0 0 {gap}px;">{content}</td></tr>'


def card(rows: str) -> str:
    """Card lilas dos dados de acesso, que recebe linhas `<tr>` prontas."""
    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'style="background-color:{COLOR_CARD};border:1px solid {COLOR_CARD_BORDER};'
        f'border-radius:14px;border-collapse:separate;">'
        f'<tr><td style="padding:20px;"><table role="presentation" width="100%" '
        f'cellpadding="0" cellspacing="0">{rows}</table></td></tr></table>'
    )


def secret_box(value: str, *, font_size: int, letter_spacing: str) -> str:
    """Caixa branca com a senha ou o codigo, em texto selecionavel."""
    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'style="background-color:{COLOR_WHITE};border:1px solid {COLOR_BRAND_LAVENDER};'
        f'border-radius:10px;border-collapse:separate;"><tr><td align="center" '
        f'style="padding:16px;font-family:{FONT_STACK};font-size:{font_size}px;'
        f'line-height:{font_size + 6}px;font-weight:700;letter-spacing:{letter_spacing};'
        f'color:{COLOR_BRAND_NAVY};text-align:center;">{escape(value)}</td></tr></table>'
    )


def security_notice(text: str) -> str:
    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'style="background-color:{COLOR_WARNING_BG};border:1px solid {COLOR_WARNING_BORDER};'
        f'border-radius:12px;border-collapse:separate;"><tr>'
        f'<td width="20" style="width:20px;padding:14px 10px 14px 14px;vertical-align:top;">'
        f'<img src="{ICON_SHIELD.src}" width="20" height="20" alt="" '
        f'style="display:block;width:20px;height:20px;border:0;"></td>'
        f'<td style="padding:14px 14px 14px 0;font-family:{FONT_STACK};font-size:13px;'
        f'line-height:18px;color:{COLOR_WARNING_TEXT};vertical-align:top;">{escape(text)}</td>'
        f"</tr></table>"
    )


def email_value(email: str) -> str:
    """E-mail de acesso, em destaque no card."""
    return (
        f'<p style="margin:0;font-family:{FONT_STACK};font-size:17px;line-height:22px;'
        f'font-weight:600;color:{COLOR_BRAND_NAVY};word-break:break-all;">'
        f"{escape(email, quote=True)}</p>"
    )


def confirmation_note(text: str) -> str:
    """Texto de apoio verde, com o icone de confirmacao."""
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0"><tr>'
        '<td width="16" style="width:16px;padding:0 8px 0 0;vertical-align:middle;">'
        f'<img src="{ICON_CHECK.src}" width="16" height="16" alt="" '
        'style="display:block;width:16px;height:16px;border:0;"></td>'
        f'<td style="font-family:{FONT_STACK};font-size:13px;line-height:18px;'
        f'color:{COLOR_SUCCESS};vertical-align:middle;">{escape(text)}</td>'
        "</tr></table>"
    )


def card_divider() -> str:
    return (
        f'<div style="height:1px;line-height:1px;font-size:0;'
        f'background-color:{COLOR_CARD_BORDER};">&nbsp;</div>'
    )


def divider() -> str:
    return (
        f'<div style="height:1px;line-height:1px;font-size:0;'
        f'background-color:{COLOR_BORDER};">&nbsp;</div>'
    )


def download_button(text: str, url: str) -> str:
    """Botao principal, que abre o link de download do aplicativo."""
    safe_url = escape(url, quote=True)
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>'
        f'<td align="center" style="border-radius:12px;background-color:{COLOR_PRIMARY};">'
        f'<a href="{safe_url}" style="display:block;padding:18px 24px;font-family:'
        f'{FONT_STACK};font-size:16px;line-height:20px;font-weight:600;'
        f'color:{COLOR_WHITE};text-decoration:none;text-align:center;">'
        f'<img src="{ICON_DOWNLOAD.src}" width="20" height="20" alt="" '
        'style="display:inline-block;width:20px;height:20px;border:0;vertical-align:-4px;'
        f'margin-right:10px;">{escape(text)}</a></td></tr></table>'
    )


def download_fallback(text: str, url: str) -> str:
    """Link alternativo, por extenso, para quando o botao nao funciona."""
    safe_url = escape(url, quote=True)
    return (
        f'<p style="margin:0 0 6px;font-family:{FONT_STACK};font-size:13px;'
        f'line-height:18px;color:{COLOR_TEXT_MUTED};text-align:center;">'
        f"{escape(text)}</p>"
        f'<p style="margin:0;font-family:{FONT_STACK};font-size:14px;line-height:19px;'
        f'font-weight:600;text-align:center;word-break:break-all;"><a href="{safe_url}" '
        f'style="color:{COLOR_PRIMARY};text-decoration:underline;">{safe_url}</a></p>'
    )


def numbered_steps(heading: str, steps: tuple[str, ...]) -> str:
    """Subtitulo e passos numerados."""
    rows = "".join(
        '<tr><td style="padding:14px 0 0;"><table role="presentation" cellpadding="0" '
        'cellspacing="0"><tr>'
        '<td width="28" style="width:28px;padding:0 12px 0 0;vertical-align:middle;">'
        '<table role="presentation" cellpadding="0" cellspacing="0"><tr>'
        f'<td width="28" height="28" align="center" style="width:28px;height:28px;'
        f'border-radius:14px;background-color:{COLOR_PRIMARY};font-family:'
        f'{FONT_STACK};font-size:13px;line-height:28px;font-weight:700;'
        f'color:{COLOR_WHITE};text-align:center;">{number}</td></tr></table></td>'
        f'<td style="font-family:{FONT_STACK};font-size:14px;line-height:19px;'
        f'color:{COLOR_TEXT};vertical-align:middle;">{escape(step)}</td>'
        "</tr></table></td></tr>"
        for number, step in enumerate(steps, start=1)
    )
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0">'
        f'<tr><td><p style="margin:0;font-family:{FONT_STACK};font-size:16px;'
        f'line-height:20px;font-weight:700;color:{COLOR_TITLE};">'
        f"{escape(heading)}</p></td></tr>{rows}</table>"
    )
