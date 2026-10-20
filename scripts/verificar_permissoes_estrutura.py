"""Verificacao ponta a ponta das permissoes de Estrutura Organizacional.

Repete, contra a Auth API real e o Servico de Usuarios real, os criterios de
permissao (HTTP 403) que as TASK-ORG-002 e TASK-ORG-004 so tinham testado contra
um resolvedor simulado. Esses criterios passaram para a TASK-AUTH-018 (decisao P3
das duas Tasks), e o HLD geral, secao 5.4, nao aceita resultado contra mock como
prova de integracao.

Cadeia exercitada: org-api -> Auth API (`GET /auth/me/permissions`, ADR-007) ->
Servico de Usuarios (`getUserAuthorization`), com o cache de autorizacao no Redis.

Para cada cenario, o script troca os perfis do usuario de teste no banco do
Servico de Usuarios, invalida o cache da Auth API e chama o org-api. Ainda nao
existe operacao HTTP para manter perfis (TASK-USER-010), por isso a troca e feita
direto no banco. Use somente no ambiente local.

Execucao (servicos ja no ar):

    python scripts/verificar_permissoes_estrutura.py

O codigo de saida e 0 quando todos os cenarios passam e 1 quando algum falha.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from typing import Any

import psycopg

# Perfil criado so para a verificacao; ele e apagado no fim da execucao.
VERIFICATION_ROLE = "verificacao-estrutura"

# Catalogo `structures` registrado no Servico de Usuarios antes dos cenarios.
# Os codigos sao os que o org-api exige; os escopos `property` e `sector` so existem para o
# cenario de permissao condicional, que nao pode autorizar.
STRUCTURES_PERMISSIONS: tuple[tuple[str, str], ...] = (
    ("structures.properties.read", "Consultar propriedades"),
    ("structures.properties.create", "Cadastrar propriedades"),
    ("structures.properties.update", "Editar e inativar propriedades"),
    ("structures.sectors.read", "Consultar setores"),
    ("structures.sectors.create", "Cadastrar setores"),
    ("structures.sectors.update", "Editar e inativar setores"),
    (
        "structures.propertyTypeSectors.update",
        "Substituir os setores de um tipo de propriedade",
    ),
    ("structures.jobTitles.read", "Consultar cargos"),
    ("structures.jobTitles.create", "Cadastrar cargos"),
    ("structures.jobTitles.update", "Editar, ativar e inativar cargos"),
    ("structures.jobTitles.delete", "Excluir cargos"),
)

# Padrao `PermissionCode` do contrato de Usuarios: exatamente tres partes. Recurso aninhado
# usa nome composto em camelCase, sem quarta parte (TASK-DOC-045).
PERMISSION_CODE = re.compile(r"^[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*$")


@dataclass(frozen=True)
class Config:
    """Enderecos e credenciais lidos do ambiente, com os padroes do Docker Compose local."""

    auth_url: str
    users_url: str
    org_url: str
    users_database_url: str
    user_id: str
    email: str
    password: str

    @classmethod
    def from_env(cls) -> Config:
        users_database_url = os.environ.get("VERIF_USERS_DATABASE_URL", "")
        if not users_database_url:
            password = os.environ.get("USUARIOS_DB_PASSWORD", "")
            if not password:
                raise ValueError(
                    "Defina VERIF_USERS_DATABASE_URL ou USUARIOS_DB_PASSWORD "
                    "para acessar o banco do Servico de Usuarios."
                )
            users_database_url = (
                f"postgresql://sura_usuarios:{password}@localhost:5432/sura_usuarios"
            )

        user_password = os.environ.get("VERIF_PASSWORD") or os.environ.get(
            "AUTH_DEV_USER_PASSWORD", ""
        )
        if not user_password:
            raise ValueError("Defina VERIF_PASSWORD ou AUTH_DEV_USER_PASSWORD.")

        return cls(
            auth_url=os.environ.get("VERIF_AUTH_URL", "http://localhost:8000/api/v1"),
            users_url=os.environ.get("VERIF_USERS_URL", "http://localhost:8020/api/v1"),
            # Por padrao, o org-api e chamado pelo ponto de entrada unico (TASK-INFRA-015).
            org_url=os.environ.get("VERIF_ORG_URL", "http://localhost:8080/api/v1"),
            users_database_url=users_database_url,
            user_id=os.environ.get("VERIF_USER_ID", "dev-user-local"),
            email=os.environ.get("VERIF_EMAIL", "admin@sura.local"),
            password=user_password,
        )


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: Any


def request(
    method: str,
    url: str,
    *,
    token: str | None = None,
    body: Any = None,
    headers: dict[str, str] | None = None,
) -> Response:
    """Faz a chamada HTTP e devolve status, headers e corpo JSON, inclusive nos erros."""

    all_headers = {"X-Correlation-ID": f"verif-estrutura-{uuid.uuid4().hex[:12]}"}
    if token:
        all_headers["Authorization"] = f"Bearer {token}"
    if headers:
        all_headers.update(headers)
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        all_headers["Content-Type"] = "application/json"

    http_request = urllib.request.Request(
        url, data=data, method=method, headers=all_headers
    )
    try:
        with urllib.request.urlopen(http_request, timeout=10) as response:
            return _read(response.status, response.headers, response.read())
    except urllib.error.HTTPError as error:
        return _read(error.code, error.headers, error.read())


def _read(status: int, headers: Any, raw: bytes) -> Response:
    try:
        body = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        body = raw.decode("utf-8", errors="replace")

    return Response(
        status=status, headers={k.lower(): v for k, v in headers.items()}, body=body
    )


class Environment:
    """Acoes sobre os servicos reais: login, catalogo, perfis e cache de autorizacao."""

    def __init__(self, config: Config, connection: psycopg.Connection) -> None:
        self.config = config
        self.connection = connection
        self._original_roles: list[str] | None = None

    def login(self) -> str:
        response = request(
            "POST",
            f"{self.config.auth_url}/auth/login",
            body={
                "email": self.config.email,
                "password": self.config.password,
                "deviceIdentifier": "verificacao-permissoes-estrutura",
            },
        )
        if response.status != 200:
            raise RuntimeError(
                f"Login falhou com HTTP {response.status}: {response.body}"
            )

        return response.body["data"]["accessToken"]

    def register_catalog(self, report: Report) -> set[str]:
        """Registra o catalogo `structures` pela operacao real `registerPermissionCatalog`.

        Primeiro tenta o catalogo completo e registra o resultado como cenario. Se ele for
        recusado, registra so os codigos que seguem o `PermissionCode` do contrato de
        Usuarios, para os demais cenarios rodarem. Devolve os codigos que ficaram de fora.
        """

        response = self._put_catalog(STRUCTURES_PERMISSIONS)
        report.check(
            "Catalogo",
            "registerPermissionCatalog aceita todos os codigos que o org-api exige",
            response,
            200,
        )
        if response.status == 200:
            return set()

        accepted = tuple(
            p for p in STRUCTURES_PERMISSIONS if PERMISSION_CODE.match(p[0])
        )
        retry = self._put_catalog(accepted)
        if retry.status != 200:
            raise RuntimeError(
                f"Registro do catalogo falhou com HTTP {retry.status}: {retry.body}"
            )

        return {code for code, _ in STRUCTURES_PERMISSIONS} - {
            code for code, _ in accepted
        }

    def _put_catalog(self, permissions: tuple[tuple[str, str], ...]) -> Response:
        return request(
            "PUT",
            f"{self.config.users_url}/permission-catalogs/structures",
            body={
                "permissions": [
                    {
                        "code": code,
                        "description": description,
                        "allowedScopes": ["property", "sector"],
                    }
                    for code, description in permissions
                ]
            },
        )

    def grant(self, permissions: list[tuple[str, str | None]]) -> None:
        """Deixa o usuario so com o perfil de verificacao, com exatamente estas permissoes."""

        with self.connection.transaction(), self.connection.cursor() as cursor:
            if self._original_roles is None:
                cursor.execute(
                    "select role_code from user_roles where user_id = %s",
                    (self.config.user_id,),
                )
                self._original_roles = [row[0] for row in cursor.fetchall()]
            cursor.execute(
                "insert into roles(code, name, protected) values (%s, %s, false) "
                "on conflict (code) do nothing",
                (VERIFICATION_ROLE, "Verificacao de Estrutura"),
            )
            cursor.execute(
                "delete from role_permissions where role_code = %s",
                (VERIFICATION_ROLE,),
            )
            for code, scope in permissions:
                cursor.execute(
                    "insert into role_permissions(role_code, permission_code, scope) "
                    "values (%s, %s, %s)",
                    (VERIFICATION_ROLE, code, scope),
                )
            cursor.execute(
                "delete from user_roles where user_id = %s", (self.config.user_id,)
            )
            cursor.execute(
                "insert into user_roles(user_id, role_code) values (%s, %s)",
                (self.config.user_id, VERIFICATION_ROLE),
            )
        self.invalidate_cache()

    def invalidate_cache(self) -> None:
        """Chama a operacao interna `invalidateAuthorizationCache`, como o Servico de Usuarios faz."""

        response = request(
            "POST",
            f"{self.config.auth_url}/auth/authorization-cache/invalidations",
            body={"userIds": [self.config.user_id]},
        )
        if response.status != 204:
            raise RuntimeError(
                f"Invalidacao do cache falhou com HTTP {response.status}: {response.body}"
            )

    def restore(self) -> None:
        """Devolve os perfis originais do usuario e apaga o perfil de verificacao."""

        with self.connection.transaction(), self.connection.cursor() as cursor:
            if self._original_roles is not None:
                cursor.execute(
                    "delete from user_roles where user_id = %s", (self.config.user_id,)
                )
                for role in self._original_roles:
                    cursor.execute(
                        "insert into user_roles(user_id, role_code) values (%s, %s)",
                        (self.config.user_id, role),
                    )
            cursor.execute(
                "delete from user_roles where role_code = %s", (VERIFICATION_ROLE,)
            )
            cursor.execute(
                "delete from role_permissions where role_code = %s",
                (VERIFICATION_ROLE,),
            )
            cursor.execute("delete from roles where code = %s", (VERIFICATION_ROLE,))
        self.invalidate_cache()


@dataclass
class Result:
    task: str
    scenario: str
    expected: str
    obtained: str
    passed: bool


@dataclass
class Report:
    results: list[Result] = field(default_factory=list)

    def check(
        self,
        task: str,
        scenario: str,
        response: Response,
        expected_status: int,
        required_permission: str | None = None,
    ) -> None:
        """Confere o status e, no 403, o `FORBIDDEN` com `details.requiredPermission` (ADR-019)."""

        expected = str(expected_status)
        obtained = str(response.status)
        passed = response.status == expected_status
        if required_permission is not None:
            expected += f" FORBIDDEN {required_permission}"
            error = (
                (response.body or {}).get("error") or {}
                if isinstance(response.body, dict)
                else {}
            )
            code = error.get("code")
            permission = (error.get("details") or {}).get("requiredPermission")
            obtained += f" {code} {permission}"
            passed = (
                passed and code == "FORBIDDEN" and permission == required_permission
            )
        self.record(task, scenario, passed, expected, obtained)

    def record(
        self, task: str, scenario: str, passed: bool, expected: str, obtained: str
    ) -> None:
        self.results.append(Result(task, scenario, expected, obtained, passed))

    def not_run(self, task: str, scenario: str, expected: str, reason: str) -> None:
        """Registra como falha um cenario que nao pode ser executado no ambiente real."""

        self.record(task, scenario, False, expected, f"nao executado: {reason}")

    def print(self) -> None:
        print(f"{'Task':<13} {'Resultado':<9} Cenario")
        for result in self.results:
            mark = "ok" if result.passed else "FALHOU"
            print(f"{result.task:<13} {mark:<9} {result.scenario}")
            if not result.passed:
                print(
                    f"{'':<23} esperado: {result.expected} | obtido: {result.obtained}"
                )
        failed = sum(1 for result in self.results if not result.passed)
        print(
            f"\n{len(self.results) - failed} de {len(self.results)} cenarios passaram."
        )

    @property
    def all_passed(self) -> bool:
        return all(result.passed for result in self.results)


JOB_TITLES_PERMISSIONS = (
    "structures.jobTitles.read",
    "structures.jobTitles.create",
    "structures.jobTitles.update",
    "structures.jobTitles.delete",
)


def only(code: str) -> list[tuple[str, str | None]]:
    """So a permissao informada, sem escopo."""

    return [(code, None)]


def all_but(code: str, family: tuple[str, ...]) -> list[tuple[str, str | None]]:
    """Todas as permissoes da familia, menos a informada, sem escopo."""

    return [(other, None) for other in family if other != code]


def verify_job_titles(environment: Environment, token: str, report: Report) -> None:
    """Criterios de permissao da TASK-ORG-004: leitura e cada acao do ciclo do cargo.

    Para cada operacao, o usuario sem a permissao exigida (mas com as demais do cargo)
    recebe 403, e o usuario so com ela consegue executar a operacao.
    """

    base = f"{environment.config.org_url}/job-titles"
    task = "TASK-ORG-004"
    read, create, update, delete = JOB_TITLES_PERMISSIONS

    def call(method: str, url: str, body: Any = None) -> Response:
        return request(method, url, token=token, body=body)

    environment.grant(all_but(read, JOB_TITLES_PERMISSIONS))
    report.check(
        task, "listJobTitles sem jobTitles.read -> 403", call("GET", base), 403, read
    )
    environment.grant(only(read))
    report.check(
        task, "listJobTitles com jobTitles.read -> 200", call("GET", base), 200
    )

    body = {"name": f"Cargo de verificacao {uuid.uuid4().hex[:8]}"}
    environment.grant(all_but(create, JOB_TITLES_PERMISSIONS))
    report.check(
        task,
        "createJobTitle sem jobTitles.create -> 403",
        call("POST", base, body),
        403,
        create,
    )
    environment.grant(only(create))
    created = call("POST", base, body)
    report.check(task, "createJobTitle com jobTitles.create -> 201", created, 201)
    if created.status != 201:
        return
    item = f"{base}/{created.body['data']['id']}"

    environment.grant(all_but(read, JOB_TITLES_PERMISSIONS))
    report.check(
        task, "getJobTitle sem jobTitles.read -> 403", call("GET", item), 403, read
    )
    environment.grant(only(read))
    report.check(task, "getJobTitle com jobTitles.read -> 200", call("GET", item), 200)

    edited = {"name": f"{body['name']} editado"}
    for operation, method, url, payload in (
        ("updateJobTitle", "PUT", item, edited),
        ("inactivateJobTitle", "POST", f"{item}/inactivate", None),
        ("activateJobTitle", "POST", f"{item}/activate", None),
    ):
        environment.grant(all_but(update, JOB_TITLES_PERMISSIONS))
        report.check(
            task,
            f"{operation} sem jobTitles.update -> 403",
            call(method, url, payload),
            403,
            update,
        )
        environment.grant(only(update))
        report.check(
            task,
            f"{operation} com jobTitles.update -> 200",
            call(method, url, payload),
            200,
        )

    environment.grant(all_but(delete, JOB_TITLES_PERMISSIONS))
    report.check(
        task,
        "deleteJobTitle sem jobTitles.delete -> 403",
        call("DELETE", item),
        403,
        delete,
    )
    environment.grant(only(delete))
    report.check(
        task, "deleteJobTitle com jobTitles.delete -> 204", call("DELETE", item), 204
    )


SECTORS_READ = "structures.sectors.read"
PROPERTY_TYPE_SECTORS_UPDATE = "structures.propertyTypeSectors.update"


def verify_property_type_sectors(
    environment: Environment, token: str, report: Report, unregistered: set[str]
) -> None:
    """Criterios de permissao da TASK-ORG-002 no vinculo de setores ao tipo de propriedade.

    A substituicao exige `structures.propertyTypeSectors.update`, e uma permissao
    condicional ao escopo `sector` (setor nao autorizado) responde 403 sem aplicar nada.
    """

    url = f"{environment.config.org_url}/property-types/hotel/sectors"
    task = "TASK-ORG-002"

    def call(method: str, **kwargs: Any) -> Response:
        return request(method, url, token=token, **kwargs)

    def current_etag() -> str:
        environment.grant(only(SECTORS_READ))
        return call("GET").headers.get("etag", "")

    environment.grant(only("structures.sectors.update"))
    report.check(
        task,
        "getPropertyTypeSectors sem sectors.read -> 403",
        call("GET"),
        403,
        SECTORS_READ,
    )
    environment.grant(only(SECTORS_READ))
    read = call("GET")
    report.check(task, "getPropertyTypeSectors com sectors.read -> 200", read, 200)

    body = {"sectorIds": []}
    etag = current_etag()
    report.check(
        task,
        "replacePropertyTypeSectors sem propertyTypeSectors.update -> 403",
        call("PUT", body=body, headers={"If-Match": etag}),
        403,
        PROPERTY_TYPE_SECTORS_UPDATE,
    )

    with_permission = (
        "replacePropertyTypeSectors com propertyTypeSectors.update -> 200"
    )
    out_of_scope = (
        "replacePropertyTypeSectors com a permissao so no escopo sector -> 403"
    )
    if PROPERTY_TYPE_SECTORS_UPDATE in unregistered:
        reason = (
            "a permissao nao pode ser registrada no catalogo do Servico de Usuarios"
        )
        report.not_run(task, with_permission, "200", reason)
        report.not_run(
            task, out_of_scope, f"403 FORBIDDEN {PROPERTY_TYPE_SECTORS_UPDATE}", reason
        )
        return

    environment.grant([(PROPERTY_TYPE_SECTORS_UPDATE, "sector")])
    response = call("PUT", body=body, headers={"If-Match": etag})
    report.check(task, out_of_scope, response, 403, PROPERTY_TYPE_SECTORS_UPDATE)
    unchanged = current_etag()
    report.record(
        task,
        "setor nao autorizado nao altera a lista (mesmo ETag)",
        unchanged == etag,
        etag,
        unchanged,
    )

    environment.grant(only(PROPERTY_TYPE_SECTORS_UPDATE))
    report.check(
        task,
        with_permission,
        call("PUT", body=body, headers={"If-Match": unchanged}),
        200,
    )


def main() -> int:
    try:
        config = Config.from_env()
    except ValueError as error:
        print(f"Configuracao invalida: {error}", file=sys.stderr)
        return 1

    report = Report()
    with psycopg.connect(config.users_database_url, autocommit=True) as connection:
        environment = Environment(config, connection)
        unregistered = environment.register_catalog(report)
        try:
            token = environment.login()
            verify_job_titles(environment, token, report)
            verify_property_type_sectors(environment, token, report, unregistered)
        finally:
            environment.restore()

    report.print()

    return 0 if report.all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
