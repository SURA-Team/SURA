"""Configuracao do notifications-api, lida de variaveis de ambiente (SPEC-040, T002).

As URLs-base das dependencias ja incluem `/api/v1` (ADR-012). Os valores de timeout,
retentativa e circuit breaker sao os padroes de desenvolvimento do tasks-api e do
chat-api: o HLD geral (secao 5.4) exige esses mecanismos, mas nao fixa os numeros.

Os prazos do despacho e da guarda vem da pesquisa da SPEC-040: reserva de 60 segundos,
espera de 5 segundos a 5 minutos e corte do push em 15 minutos (D4), aparelho por 7 dias
(D9) e guarda de 30 dias (D15). As credenciais do FCM e do APNs ficam vazias por padrao:
as contas da empresa ainda sao `PENDENTE` (ADR-060), e `local` e `test` usam o emissor
simulado (D8).
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"
# Ambientes em que as rotas internas dispensam o token de servico (ADR-031) e em que o
# push vai ao emissor simulado (D8). Fora deles, o servico nao sobe sem
# `SERVICE_CLIENT_SECRET`, como o tasks-api.
ENVS_WITHOUT_SERVICE_TOKEN = ("local", "test")
DEFAULT_TIMEOUT_SECONDS = 2.0
DEFAULT_MAX_RETRIES = 1
DEFAULT_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_CIRCUIT_RESET_SECONDS = 30.0
DEFAULT_AUTH_API_BASE_URL = "http://localhost:8000/api/v1"
DEFAULT_USERS_API_BASE_URL = "http://localhost:8020/api/v1"
DEFAULT_JWT_ISSUER = "sura-auth-api"
# Despacho (D4).
DEFAULT_DISPATCH_LEASE_SECONDS = 60
DEFAULT_DISPATCH_RETRY_MIN_SECONDS = 5
DEFAULT_DISPATCH_RETRY_MAX_SECONDS = 300
DEFAULT_DISPATCH_INTERVAL_SECONDS = 30
DEFAULT_DISPATCH_BATCH_SIZE = 50
DEFAULT_PUSH_CUTOFF_SECONDS = 900
# Aparelho (D9) e guarda (D15).
DEFAULT_DEVICE_TTL_DAYS = 7
DEFAULT_RETENTION_DAYS = 30
# Emissores (D8): tempo limite de cada pedido ao FCM e ao APNs.
DEFAULT_PUSH_TIMEOUT_SECONDS = 5.0


@dataclass(frozen=True)
class DependencySettings:
    """Endereco e limites de chamada de um servico de que o notifications-api depende."""

    base_url: str
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    max_retries: int = DEFAULT_MAX_RETRIES
    circuit_failure_threshold: int = DEFAULT_CIRCUIT_FAILURE_THRESHOLD
    circuit_reset_seconds: float = DEFAULT_CIRCUIT_RESET_SECONDS


@dataclass(frozen=True)
class FcmSettings:
    """Conta de servico do Firebase para o FCM HTTP v1 (D8). Vazia: Android desligado."""

    project_id: str = ""
    client_email: str = ""
    private_key: str = field(default="", repr=False)

    @property
    def configured(self) -> bool:
        return bool(self.project_id and self.client_email and self.private_key)


@dataclass(frozen=True)
class ApnsSettings:
    """Chave de autenticacao do APNs (D8). Vazia: iPhone desligado."""

    team_id: str = ""
    key_id: str = ""
    private_key: str = field(default="", repr=False)
    bundle_id: str = ""
    use_sandbox: bool = False

    @property
    def configured(self) -> bool:
        return bool(self.team_id and self.key_id and self.private_key and self.bundle_id)


@dataclass(frozen=True)
class NotificationsSettings:
    """Valores de configuracao do Servico de Notificacoes."""

    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV
    auth_api: DependencySettings = DependencySettings(DEFAULT_AUTH_API_BASE_URL)
    users_api: DependencySettings = DependencySettings(DEFAULT_USERS_API_BASE_URL)
    jwt_issuer: str = DEFAULT_JWT_ISSUER
    # Segredo do notifications-api para pedir o token de servico a Auth API (ADR-031).
    service_client_secret: str = field(default="", repr=False)
    dispatch_lease_seconds: int = DEFAULT_DISPATCH_LEASE_SECONDS
    dispatch_retry_min_seconds: int = DEFAULT_DISPATCH_RETRY_MIN_SECONDS
    dispatch_retry_max_seconds: int = DEFAULT_DISPATCH_RETRY_MAX_SECONDS
    dispatch_interval_seconds: int = DEFAULT_DISPATCH_INTERVAL_SECONDS
    dispatch_batch_size: int = DEFAULT_DISPATCH_BATCH_SIZE
    push_cutoff_seconds: int = DEFAULT_PUSH_CUTOFF_SECONDS
    device_ttl_days: int = DEFAULT_DEVICE_TTL_DAYS
    retention_days: int = DEFAULT_RETENTION_DAYS
    push_timeout_seconds: float = DEFAULT_PUSH_TIMEOUT_SECONDS
    fcm: FcmSettings = FcmSettings()
    apns: ApnsSettings = ApnsSettings()

    @property
    def uses_fake_push(self) -> bool:
        """Em `local` e `test`, o push vai ao emissor simulado (D8)."""

        return self.sura_env in ENVS_WITHOUT_SERVICE_TOKEN


def load_notifications_settings(env: Mapping[str, str] | None = None) -> NotificationsSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()
    service_client_secret = _read_string(source, "SERVICE_CLIENT_SECRET", "")
    if sura_env not in ENVS_WITHOUT_SERVICE_TOKEN and not service_client_secret:
        raise ValueError("SERVICE_CLIENT_SECRET e obrigatorio fora de local e test (ADR-031).")

    retry_min = _read_positive_int(
        source, "NOTIFICATIONS_DISPATCH_RETRY_MIN_SECONDS", DEFAULT_DISPATCH_RETRY_MIN_SECONDS
    )
    retry_max = _read_positive_int(
        source, "NOTIFICATIONS_DISPATCH_RETRY_MAX_SECONDS", DEFAULT_DISPATCH_RETRY_MAX_SECONDS
    )
    if retry_max < retry_min:
        raise ValueError(
            "NOTIFICATIONS_DISPATCH_RETRY_MAX_SECONDS deve ser maior ou igual a "
            "NOTIFICATIONS_DISPATCH_RETRY_MIN_SECONDS."
        )

    return NotificationsSettings(
        database_url=_normalize_database_url(
            _read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL)
        ),
        sura_env=sura_env,
        auth_api=_read_dependency(source, "AUTH_API", DEFAULT_AUTH_API_BASE_URL),
        users_api=_read_dependency(source, "USERS_API", DEFAULT_USERS_API_BASE_URL),
        jwt_issuer=_read_string(source, "JWT_ISSUER", DEFAULT_JWT_ISSUER),
        service_client_secret=service_client_secret,
        dispatch_lease_seconds=_read_positive_int(
            source, "NOTIFICATIONS_DISPATCH_LEASE_SECONDS", DEFAULT_DISPATCH_LEASE_SECONDS
        ),
        dispatch_retry_min_seconds=retry_min,
        dispatch_retry_max_seconds=retry_max,
        dispatch_interval_seconds=_read_positive_int(
            source, "NOTIFICATIONS_DISPATCH_INTERVAL_SECONDS", DEFAULT_DISPATCH_INTERVAL_SECONDS
        ),
        dispatch_batch_size=_read_positive_int(
            source, "NOTIFICATIONS_DISPATCH_BATCH_SIZE", DEFAULT_DISPATCH_BATCH_SIZE
        ),
        push_cutoff_seconds=_read_positive_int(
            source, "NOTIFICATIONS_PUSH_CUTOFF_SECONDS", DEFAULT_PUSH_CUTOFF_SECONDS
        ),
        device_ttl_days=_read_positive_int(
            source, "NOTIFICATIONS_DEVICE_TTL_DAYS", DEFAULT_DEVICE_TTL_DAYS
        ),
        retention_days=_read_positive_int(
            source, "NOTIFICATIONS_RETENTION_DAYS", DEFAULT_RETENTION_DAYS
        ),
        push_timeout_seconds=_read_positive_float(
            source, "NOTIFICATIONS_PUSH_TIMEOUT_SECONDS", DEFAULT_PUSH_TIMEOUT_SECONDS
        ),
        fcm=FcmSettings(
            project_id=_read_string(source, "NOTIFICATIONS_FCM_PROJECT_ID", ""),
            client_email=_read_string(source, "NOTIFICATIONS_FCM_CLIENT_EMAIL", ""),
            private_key=_read_private_key(source, "NOTIFICATIONS_FCM_PRIVATE_KEY"),
        ),
        apns=ApnsSettings(
            team_id=_read_string(source, "NOTIFICATIONS_APNS_TEAM_ID", ""),
            key_id=_read_string(source, "NOTIFICATIONS_APNS_KEY_ID", ""),
            private_key=_read_private_key(source, "NOTIFICATIONS_APNS_PRIVATE_KEY"),
            bundle_id=_read_string(source, "NOTIFICATIONS_APNS_BUNDLE_ID", ""),
            use_sandbox=_read_bool(source, "NOTIFICATIONS_APNS_USE_SANDBOX", False),
        ),
    )


def _read_dependency(
    source: Mapping[str, str], prefix: str, default_base_url: str
) -> DependencySettings:
    """Le `<PREFIXO>_BASE_URL`, `_TIMEOUT_SECONDS`, `_MAX_RETRIES` e os do circuit breaker."""

    return DependencySettings(
        base_url=_read_string(source, f"{prefix}_BASE_URL", default_base_url),
        timeout_seconds=_read_positive_float(
            source, f"{prefix}_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS
        ),
        max_retries=_read_non_negative_int(source, f"{prefix}_MAX_RETRIES", DEFAULT_MAX_RETRIES),
        circuit_failure_threshold=_read_positive_int(
            source, f"{prefix}_CIRCUIT_FAILURE_THRESHOLD", DEFAULT_CIRCUIT_FAILURE_THRESHOLD
        ),
        circuit_reset_seconds=_read_positive_float(
            source, f"{prefix}_CIRCUIT_RESET_SECONDS", DEFAULT_CIRCUIT_RESET_SECONDS
        ),
    )


def _read_private_key(source: Mapping[str, str], name: str) -> str:
    """Chave PEM; aceita `\\n` literal, como costuma vir de um arquivo `.env`."""

    return _read_string(source, name, "").replace("\\n", "\n")


def _read_string(source: Mapping[str, str], name: str, default: str) -> str:
    value = source.get(name)
    if value is None or not value.strip():
        return default
    return value.strip()


def _read_bool(source: Mapping[str, str], name: str, default: bool) -> bool:
    raw_value = source.get(name)
    if raw_value is None or not raw_value.strip():
        return default
    value = raw_value.strip().lower()
    if value in {"1", "true", "sim", "yes"}:
        return True
    if value in {"0", "false", "nao", "no"}:
        return False
    raise ValueError(f"{name} deve ser true ou false.")


def _read_positive_float(source: Mapping[str, str], name: str, default: float) -> float:
    raw_value = source.get(name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        value = float(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um numero positivo.") from exc
    if value <= 0:
        raise ValueError(f"{name} deve ser um numero positivo.")
    return value


def _read_positive_int(source: Mapping[str, str], name: str, default: int) -> int:
    value = _read_non_negative_int(source, name, default)
    if value == 0:
        raise ValueError(f"{name} deve ser um inteiro positivo.")
    return value


def _read_non_negative_int(source: Mapping[str, str], name: str, default: int) -> int:
    raw_value = source.get(name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um inteiro nao negativo.") from exc
    if value < 0:
        raise ValueError(f"{name} deve ser um inteiro nao negativo.")
    return value


def _normalize_database_url(database_url: str) -> str:
    """Normaliza URLs PostgreSQL para o driver psycopg 3 no SQLAlchemy."""

    if database_url.startswith("postgresql://"):
        return f"postgresql+psycopg://{database_url.removeprefix('postgresql://')}"
    return database_url
