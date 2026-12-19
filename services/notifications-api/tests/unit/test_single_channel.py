"""Um canal so de aviso (SPEC-040, T111; FR-001, FR-017, FR-018 e SC-001).

- So o `notifications-api` cita os enderecos do FCM e do APNs ou guarda token de push;
  os outros servicos e o `sura-common` publicam o evento (FR-001 e SC-001).
- O servico nao trata silencio de conversa nem chama o Chat: quem recebe e o silencio
  ficam no `chat-api` (FR-017; D20).
- Nao ha rota nem tela para desligar tipos de aviso (FR-018).

Os testes leem o repositorio como texto: rodam no CI, que tem o monorepo inteiro.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import fields
from pathlib import Path

from notifications_api.main import create_app
from notifications_api.settings import NotificationsSettings

SERVICE_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = SERVICE_ROOT.parents[1]
SOURCE = SERVICE_ROOT / "src" / "notifications_api"
CONTRACT = REPO_ROOT / "docs" / "04-contratos" / "openapi" / "notificacoes.openapi.yaml"
MOBILE_SRC = REPO_ROOT / "apps" / "mobile" / "src"

PUSH_PROVIDER_HOSTS = re.compile(r"fcm\.googleapis\.com|push\.apple\.com")
PUSH_TOKEN_STORAGE = re.compile(r"push_token|pushToken|fcm_token|apns_token|device_token")
SKIPPED_DIRS = {".venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache"}

# Operacoes do contrato de Notificacoes: nenhuma liga ou desliga tipos de aviso.
CONTRACT_OPERATIONS = {
    "listNotifications",
    "getNotificationUnreadSummary",
    "listUnreadNotificationItems",
    "markNotificationsAsRead",
    "markAllNotificationsAsRead",
    "registerPushDevice",
    "removePushDevice",
    "publishNotifications",
}
PREFERENCE_WORDS = re.compile(
    r"prefer[eê]nc|preference|silenc|\bmute|\bmuted|snooze|unsubscribe|opt-?out|"
    r"desligar|desativar avisos|notification-?settings",
    re.IGNORECASE,
)


def _python_files(root: Path) -> Iterator[Path]:
    for path in root.rglob("*.py"):
        if not SKIPPED_DIRS.intersection(path.parts):
            yield path


def _other_backend_files() -> Iterator[Path]:
    """Codigo Python dos outros servicos e do sura-common (codigo, migracoes e testes)."""

    for service in sorted((REPO_ROOT / "services").iterdir()):
        if service.is_dir() and service.name != "notifications-api":
            yield from _python_files(service)
    yield from _python_files(REPO_ROOT / "packages" / "python")


def _offenders(files: Iterator[Path], pattern: re.Pattern[str]) -> list[str]:
    found = []
    for path in files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        if pattern.search(text):
            found.append(str(path.relative_to(REPO_ROOT)))
    return found


def test_so_o_servico_de_notificacoes_cita_o_fcm_e_o_apns() -> None:
    assert _offenders(_other_backend_files(), PUSH_PROVIDER_HOSTS) == []
    # O aplicativo tambem nao chama o fornecedor: so registra o token no servico.
    app_files = (
        path
        for path in MOBILE_SRC.rglob("*")
        if path.suffix in {".js", ".jsx", ".ts", ".tsx"}
        and not SKIPPED_DIRS.intersection(path.parts)
    )
    assert _offenders(app_files, PUSH_PROVIDER_HOSTS) == []
    assert _offenders(_python_files(SOURCE), PUSH_PROVIDER_HOSTS), "o servico deve citar os dois"


def test_so_o_servico_de_notificacoes_guarda_token_de_push() -> None:
    assert _offenders(_other_backend_files(), PUSH_TOKEN_STORAGE) == []


def test_o_servico_nao_trata_silencio_de_conversa() -> None:
    silence = re.compile(r"silenc|\bmute|\bmuted|snooze", re.IGNORECASE)
    assert _offenders(_python_files(SOURCE), silence) == []


def test_o_servico_nao_chama_o_chat() -> None:
    settings_fields = {field.name for field in fields(NotificationsSettings)}
    assert not any("chat" in name for name in settings_fields)
    clients = SOURCE / "infrastructure" / "clients"
    assert not [path.name for path in clients.glob("*.py") if "chat" in path.name]
    chat_calls = re.compile(r"CHAT_API|chat_api\b|chat-api:|:8040|ChatApi")
    assert _offenders(_python_files(SOURCE / "infrastructure"), chat_calls) == []
    assert _offenders(_python_files(SOURCE / "application"), chat_calls) == []


def test_nao_ha_rota_para_desligar_tipos_de_aviso() -> None:
    operations = {
        operation["operationId"]: path
        for path, methods in create_app().openapi()["paths"].items()
        for operation in methods.values()
        if path.startswith("/api/v1/")
    }

    assert set(operations) == CONTRACT_OPERATIONS
    for path in operations.values():
        assert not PREFERENCE_WORDS.search(path), path


def test_o_contrato_nao_tem_rota_para_desligar_tipos_de_aviso() -> None:
    paths = re.findall(r"^  (/[^:]+):", CONTRACT.read_text(encoding="utf-8"), re.MULTILINE)

    assert paths
    assert [path for path in paths if PREFERENCE_WORDS.search(path)] == []


def test_o_aplicativo_nao_tem_tela_para_desligar_tipos_de_aviso() -> None:
    screens = [
        path.relative_to(MOBILE_SRC / "app").as_posix()
        for path in (MOBILE_SRC / "app").rglob("*")
        if path.suffix in {".js", ".jsx", ".ts", ".tsx"}
    ]

    assert screens
    assert [screen for screen in screens if PREFERENCE_WORDS.search(screen)] == []
