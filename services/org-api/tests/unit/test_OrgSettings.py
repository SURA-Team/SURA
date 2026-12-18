from __future__ import annotations

import pytest

from org_api.settings import OrgSettings, load_org_settings


def test_LoadOrgSettingsUsaPadroesSemVariaveis() -> None:
    assert load_org_settings({}) == OrgSettings()


def test_LoadOrgSettingsLeAsVariaveisDaAuthApi() -> None:
    settings = load_org_settings(
        {
            "AUTH_API_BASE_URL": "http://auth-api:8000",
            "AUTH_API_TIMEOUT_SECONDS": "1.5",
            "AUTH_API_MAX_RETRIES": "0",
            "AUTH_API_CIRCUIT_FAILURE_THRESHOLD": "3",
            "AUTH_API_CIRCUIT_RESET_SECONDS": "10",
        }
    )

    assert settings.auth_api_base_url == "http://auth-api:8000"
    assert settings.auth_api_timeout_seconds == 1.5
    assert settings.auth_api_max_retries == 0
    assert settings.auth_api_circuit_failure_threshold == 3
    assert settings.auth_api_circuit_reset_seconds == 10


def test_LoadOrgSettingsLeAsVariaveisDoServicoDeUsuarios() -> None:
    settings = load_org_settings(
        {
            "USERS_API_BASE_URL": "http://toxiproxy:8668",
            "USERS_API_TIMEOUT_SECONDS": "0.5",
            "USERS_API_MAX_RETRIES": "0",
            "USERS_API_CIRCUIT_FAILURE_THRESHOLD": "2",
            "USERS_API_CIRCUIT_RESET_SECONDS": "5",
        }
    )

    assert settings.users_api_base_url == "http://toxiproxy:8668"
    assert settings.users_api_timeout_seconds == 0.5
    assert settings.users_api_max_retries == 0
    assert settings.users_api_circuit_failure_threshold == 2
    assert settings.users_api_circuit_reset_seconds == 5


def test_LoadOrgSettingsUsaSessentaSegundosDeCachePorPadrao() -> None:
    assert load_org_settings({}).users_api_link_count_cache_ttl_seconds == 60


def test_LoadOrgSettingsLeAValidadeDoCacheDaContagem() -> None:
    settings = load_org_settings({"USERS_API_LINK_COUNT_CACHE_TTL_SECONDS": "15.5"})

    assert settings.users_api_link_count_cache_ttl_seconds == 15.5


def test_LoadOrgSettingsUsaQuinzeSegundosNoCancelamentoPorPadrao() -> None:
    assert load_org_settings({}).users_api_cancellation_timeout_seconds == 15


def test_LoadOrgSettingsLeOTimeoutDoCancelamento() -> None:
    settings = load_org_settings({"USERS_API_CANCELLATION_TIMEOUT_SECONDS": "7.5"})

    assert settings.users_api_cancellation_timeout_seconds == 7.5


def test_LoadOrgSettingsLeOSegredoDoServicoSemMostraLo() -> None:
    settings = load_org_settings({"SERVICE_CLIENT_SECRET": "segredo-de-teste"})

    assert load_org_settings({}).service_client_secret == ""
    assert settings.service_client_secret == "segredo-de-teste"
    assert "segredo-de-teste" not in repr(settings)


@pytest.mark.parametrize("env", ["development", "staging", "production", " Production "])
@pytest.mark.parametrize("secret", [{}, {"SERVICE_CLIENT_SECRET": "  "}], ids=["ausente", "vazio"])
def test_ForaDeLocalETestOSegredoEObrigatorio(env: str, secret: dict[str, str]) -> None:
    # SPEC-010, plano, D29. A mensagem diz o que falta, sem mostrar valor de configuracao.
    with pytest.raises(ValueError) as error:
        load_org_settings(
            {"SURA_ENV": env, "DATABASE_URL": "postgresql://u:senha-do-banco@db/org"} | secret
        )

    assert str(error.value) == (
        "SERVICE_CLIENT_SECRET e obrigatorio fora de local e test (ADR-031)."
    )


@pytest.mark.parametrize("env", ["development", "staging", "production"])
def test_ForaDeLocalETestComOSegredoAConfiguracaoCarrega(env: str) -> None:
    settings = load_org_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})

    assert (settings.sura_env, settings.service_client_secret) == (env, "segredo-de-teste")


@pytest.mark.parametrize("env", ["local", "test", "LOCAL"])
def test_EmLocalETestOSegredoEOpcional(env: str) -> None:
    assert load_org_settings({"SURA_ENV": env}).service_client_secret == ""


@pytest.mark.parametrize(
    "env",
    [
        {"USERS_API_CANCELLATION_TIMEOUT_SECONDS": "0"},
        {"USERS_API_CANCELLATION_TIMEOUT_SECONDS": "abc"},
        {"USERS_API_LINK_COUNT_CACHE_TTL_SECONDS": "-1"},
        {"USERS_API_LINK_COUNT_CACHE_TTL_SECONDS": "abc"},
        {"USERS_API_TIMEOUT_SECONDS": "0"},
        {"USERS_API_MAX_RETRIES": "-1"},
        {"USERS_API_CIRCUIT_FAILURE_THRESHOLD": "1.5"},
        {"USERS_API_CIRCUIT_RESET_SECONDS": "abc"},
    ],
)
def test_LoadOrgSettingsRecusaValoresInvalidosDoServicoDeUsuarios(env: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        load_org_settings(env)


def test_LoadOrgSettingsLeAsVariaveisDoServicoDeArquivos() -> None:
    settings = load_org_settings(
        {
            "FILES_API_BASE_URL": "http://toxiproxy:8668",
            "FILES_API_TIMEOUT_SECONDS": "0.5",
            "FILES_API_MAX_RETRIES": "0",
            "FILES_API_CIRCUIT_FAILURE_THRESHOLD": "2",
            "FILES_API_CIRCUIT_RESET_SECONDS": "5",
        }
    )

    assert settings.files_api_base_url == "http://toxiproxy:8668"
    assert settings.files_api_timeout_seconds == 0.5
    assert settings.files_api_max_retries == 0
    assert settings.files_api_circuit_failure_threshold == 2
    assert settings.files_api_circuit_reset_seconds == 5


@pytest.mark.parametrize(
    "env",
    [
        {"FILES_API_TIMEOUT_SECONDS": "0"},
        {"FILES_API_MAX_RETRIES": "-1"},
        {"FILES_API_CIRCUIT_FAILURE_THRESHOLD": "1.5"},
        {"FILES_API_CIRCUIT_RESET_SECONDS": "abc"},
    ],
)
def test_LoadOrgSettingsRecusaValoresInvalidosDoServicoDeArquivos(env: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        load_org_settings(env)


def test_LoadOrgSettingsUsaABrasilApiRealPorPadrao() -> None:
    # TASK-ORG-054, ADR-033: BrasilAPI real em todos os ambientes, inclusive o local.
    settings = load_org_settings({})

    assert settings.brasilapi_base_url == "https://brasilapi.com.br/api"
    assert settings.brasilapi_timeout_seconds == 2.0
    assert settings.brasilapi_max_retries == 1


def test_LoadOrgSettingsLeAsVariaveisDaBrasilApi() -> None:
    settings = load_org_settings(
        {
            "BRASILAPI_BASE_URL": "http://localhost:9999/api",
            "BRASILAPI_TIMEOUT_SECONDS": "0.5",
            "BRASILAPI_MAX_RETRIES": "0",
            "BRASILAPI_CIRCUIT_FAILURE_THRESHOLD": "2",
            "BRASILAPI_CIRCUIT_RESET_SECONDS": "5",
        }
    )

    assert settings.brasilapi_base_url == "http://localhost:9999/api"
    assert settings.brasilapi_timeout_seconds == 0.5
    assert settings.brasilapi_max_retries == 0
    assert settings.brasilapi_circuit_failure_threshold == 2
    assert settings.brasilapi_circuit_reset_seconds == 5


@pytest.mark.parametrize(
    "env",
    [
        {"BRASILAPI_TIMEOUT_SECONDS": "0"},
        {"BRASILAPI_MAX_RETRIES": "-1"},
        {"BRASILAPI_CIRCUIT_FAILURE_THRESHOLD": "0"},
        {"BRASILAPI_CIRCUIT_RESET_SECONDS": "abc"},
    ],
)
def test_LoadOrgSettingsRecusaValoresInvalidosDaBrasilApi(env: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        load_org_settings(env)


def test_LoadOrgSettingsUsaOViaCepRealPorPadrao() -> None:
    # SPEC-005, D4: os mesmos padroes do users-api (ADR-027).
    settings = load_org_settings({})

    assert settings.viacep_base_url == "https://viacep.com.br/ws"
    assert settings.viacep_timeout_seconds == 2.0
    assert settings.viacep_max_retries == 1
    assert settings.viacep_circuit_failure_threshold == 5
    assert settings.viacep_circuit_reset_seconds == 30.0


def test_LoadOrgSettingsLeAsVariaveisDoViaCep() -> None:
    settings = load_org_settings(
        {
            "VIACEP_BASE_URL": "http://localhost:9998/ws",
            "VIACEP_TIMEOUT_SECONDS": "0.5",
            "VIACEP_MAX_RETRIES": "0",
            "VIACEP_CIRCUIT_FAILURE_THRESHOLD": "2",
            "VIACEP_CIRCUIT_RESET_SECONDS": "5",
        }
    )

    assert settings.viacep_base_url == "http://localhost:9998/ws"
    assert settings.viacep_timeout_seconds == 0.5
    assert settings.viacep_max_retries == 0
    assert settings.viacep_circuit_failure_threshold == 2
    assert settings.viacep_circuit_reset_seconds == 5


@pytest.mark.parametrize(
    "env",
    [
        {"VIACEP_TIMEOUT_SECONDS": "0"},
        {"VIACEP_MAX_RETRIES": "-1"},
        {"VIACEP_CIRCUIT_FAILURE_THRESHOLD": "0"},
        {"VIACEP_CIRCUIT_RESET_SECONDS": "abc"},
    ],
)
def test_LoadOrgSettingsRecusaValoresInvalidosDoViaCep(env: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        load_org_settings(env)


def test_LoadOrgSettingsLeOAmbienteDosLogs() -> None:
    assert load_org_settings({}).sura_env == "local"
    settings = load_org_settings(
        {"SURA_ENV": " Development ", "SERVICE_CLIENT_SECRET": "segredo-de-teste"}
    )
    assert settings.sura_env == "development"


def test_LoadOrgSettingsNormalizaAUrlDoPostgres() -> None:
    settings = load_org_settings(
        {"ORG_REPOSITORY_BACKEND": "postgres", "DATABASE_URL": "postgresql://u:p@db/org"}
    )

    assert settings.repository_backend == "postgres"
    assert settings.database_url == "postgresql+psycopg://u:p@db/org"


@pytest.mark.parametrize(
    "env",
    [
        {"ORG_REPOSITORY_BACKEND": "mysql"},
        {"ORG_REPOSITORY_BACKEND": "postgres"},
        {"AUTH_API_TIMEOUT_SECONDS": "0"},
        {"AUTH_API_MAX_RETRIES": "-1"},
        {"AUTH_API_CIRCUIT_FAILURE_THRESHOLD": "0.5"},
        {"AUTH_API_CIRCUIT_FAILURE_THRESHOLD": "0"},
        {"AUTH_API_CIRCUIT_FAILURE_THRESHOLD": "2.0"},
    ],
)
def test_LoadOrgSettingsRecusaValoresInvalidos(env: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        load_org_settings(env)


def test_DatabaseUrlNaoApareceNoRepr() -> None:
    settings = load_org_settings(
        {"ORG_REPOSITORY_BACKEND": "postgres", "DATABASE_URL": "postgresql://u:segredo@db/org"}
    )

    assert "segredo" not in repr(settings)


def test_LoadOrgSettingsLeOEmissorDoTokenDeServico() -> None:
    # Token de servico das rotas internas (ADR-031; SPEC-013, T055).
    assert load_org_settings({}).jwt_issuer == "sura-auth-api"
    assert load_org_settings({"JWT_ISSUER": "outro"}).jwt_issuer == "outro"


def test_LoadOrgSettingsLeOLimiteDaConsultaDeNomesDoHistorico() -> None:
    assert load_org_settings({}).history_names_timeout_seconds == 1

    settings = load_org_settings({"HISTORY_NAMES_TIMEOUT_SECONDS": "0.3"})

    assert settings.history_names_timeout_seconds == 0.3
    with pytest.raises(ValueError, match="HISTORY_NAMES_TIMEOUT_SECONDS"):
        load_org_settings({"HISTORY_NAMES_TIMEOUT_SECONDS": "0"})


def test_LoadOrgSettingsLeOTetoDaExportacaoDoHistorico() -> None:
    assert load_org_settings({}).history_export_max_items == 50_000
    assert load_org_settings({"HISTORY_EXPORT_MAX_ITEMS": "10"}).history_export_max_items == 10
    with pytest.raises(ValueError, match="HISTORY_EXPORT_MAX_ITEMS"):
        load_org_settings({"HISTORY_EXPORT_MAX_ITEMS": "0"})
