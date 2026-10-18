from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.engine import Engine, make_url

REPO_ROOT = Path(__file__).resolve().parents[1]
AUTH_API_SRC = REPO_ROOT / "services" / "auth-api" / "src"

ENV_FILE_PATH = REPO_ROOT / "infra" / "compose" / ".env"


def main() -> int:
    selected_database_url: str | None = None

    try:
        auth_modules = load_auth_api_modules()
        environment = load_environment_from_file(ENV_FILE_PATH)
        settings = auth_modules.load_auth_settings(environment)
        engine, selected_database_url = create_engine_with_host_fallback(settings.database_url)

        try:
            credential_repository = auth_modules.PostgresCredentialRepository(
                auth_modules.create_session_factory(engine)
            )
            result = auth_modules.ensure_admin_user(
                settings,
                credential_repository,
                auth_modules.PasswordService(),
            )
        finally:
            engine.dispose()
    except FileNotFoundError as exc:
        _print_error(str(exc))
        return 1
    except ValueError as exc:
        _print_error(f"Configuracao invalida: {exc}")
        return 1
    except SQLAlchemyError as exc:
        _print_error(f"Falha de banco de dados ao criar o usuario admin: {exc}")
        return 1
    except Exception as exc:
        _print_error(f"Falha inesperada ao criar o usuario admin: {exc}")
        return 1

    if result.created:
        print(
            "Credencial do administrador criada com sucesso "
            f"(id={result.credential.user_id}, roles={','.join(result.credential.roles)}, "
            f"database_host={_database_host_label(selected_database_url)})"
        )
        return 0

    print(
        "Credencial do administrador ja existe para o identificador informado "
        f"(id={result.credential.user_id}, roles={','.join(result.credential.roles)}, "
        f"database_host={_database_host_label(selected_database_url)})"
    )
    return 0


def load_environment_from_file(env_file_path: Path) -> Mapping[str, str]:
    if not env_file_path.is_file():
        raise FileNotFoundError(
            f"Arquivo de ambiente nao encontrado em: {env_file_path}"
        )

    environment = dict(os.environ)

    for line in env_file_path.read_text(encoding="utf-8").splitlines():
        stripped_line = line.strip()

        if not stripped_line or stripped_line.startswith("#"):
            continue

        key, separator, raw_value = stripped_line.partition("=")

        if not separator:
            continue

        environment[key.strip()] = _strip_optional_quotes(raw_value.strip())

    return environment


def _strip_optional_quotes(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]

    return value


def create_engine_with_host_fallback(database_url: str) -> tuple[Engine, str]:
    auth_modules = load_auth_api_modules()
    primary_engine = auth_modules.create_database_engine(database_url)

    try:
        auth_modules.check_database_connection(primary_engine)
        return primary_engine, database_url
    except SQLAlchemyError as exc:
        fallback_database_url = _build_localhost_fallback_database_url(database_url)

        if fallback_database_url is None or not _is_hostname_resolution_error(exc):
            primary_engine.dispose()
            raise

        primary_engine.dispose()
        fallback_engine = auth_modules.create_database_engine(fallback_database_url)
        auth_modules.check_database_connection(fallback_engine)
        print(
            "DATABASE_URL usa o host interno 'postgres'. "
            "Como o script esta rodando fora do Docker, foi aplicado fallback para 'localhost'."
        )
        return fallback_engine, fallback_database_url


def _build_localhost_fallback_database_url(database_url: str) -> str | None:
    parsed_url = make_url(database_url)

    if parsed_url.host != "postgres":
        return None

    return parsed_url.set(host="localhost").render_as_string(hide_password=False)


def _is_hostname_resolution_error(exc: SQLAlchemyError) -> bool:
    error_message = str(exc).lower()
    return "failed to resolve host" in error_message or "getaddrinfo failed" in error_message


def _database_host_label(database_url: str | None) -> str:
    if not database_url:
        return "unknown"

    return make_url(database_url).host or "unknown"


class AuthApiModules:
    def __init__(
        self,
        *,
        ensure_admin_user: object,
        PasswordService: object,
        check_database_connection: object,
        create_database_engine: object,
        create_session_factory: object,
        PostgresCredentialRepository: object,
        load_auth_settings: object,
    ) -> None:
        self.ensure_admin_user = ensure_admin_user
        self.PasswordService = PasswordService
        self.check_database_connection = check_database_connection
        self.create_database_engine = create_database_engine
        self.create_session_factory = create_session_factory
        self.PostgresCredentialRepository = PostgresCredentialRepository
        self.load_auth_settings = load_auth_settings


def load_auth_api_modules() -> AuthApiModules:
    if str(AUTH_API_SRC) not in sys.path:
        sys.path.insert(0, str(AUTH_API_SRC))

    from auth_api.application.admin_user_bootstrap import ensure_admin_user
    from auth_api.application.password_service import PasswordService
    from auth_api.infrastructure.database import (
        check_database_connection,
        create_database_engine,
        create_session_factory,
    )
    from auth_api.infrastructure.repositories import PostgresCredentialRepository
    from auth_api.settings import load_auth_settings

    return AuthApiModules(
        ensure_admin_user=ensure_admin_user,
        PasswordService=PasswordService,
        check_database_connection=check_database_connection,
        create_database_engine=create_database_engine,
        create_session_factory=create_session_factory,
        PostgresCredentialRepository=PostgresCredentialRepository,
        load_auth_settings=load_auth_settings,
    )


def _print_error(message: str) -> None:
    print(message, file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
