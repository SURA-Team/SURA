from __future__ import annotations

import logging

import pytest
from sqlalchemy import func, select
from sqlalchemy.pool import StaticPool

from users_api.application.property_manager_candidate_queries import (
    PROPERTY_MANAGER_PERMISSION,
    PropertyManagerCandidateQueries,
)
from users_api.domain.job_title_roles import RoleRef
from users_api.domain.user import COLLABORATOR_STATUSES, UserStatus
from users_api.infrastructure.database import (
    Base,
    JobTitleRoleModel,
    PermissionModel,
    RolePermissionModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.infrastructure.postgres_job_title_roles_repository import (
    PostgresJobTitleRolesRepository,
)
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)
from users_api.seed_local import (
    LOCAL_JOB_TITLE_ROLES,
    LOCAL_LINKS,
    LOCAL_NAMES,
    LOCAL_ROLES,
    LOCAL_USER_ROLES,
    LOCAL_USERS,
    MISSING_PERMISSION_MESSAGE,
    MISSING_TASKS_PERMISSION_MESSAGE,
    TASKS_PERMISSIONS,
    seed_local_users,
)
from users_api.settings import UsersSettings

LOCAL = UsersSettings(sura_env="local")


@pytest.fixture
def factory():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    return create_session_factory(engine)


def _count(factory, model=UserModel) -> int:
    with factory() as session:
        return session.scalar(select(func.count()).select_from(model))


def test_CargaERepetivelSemDuplicar(factory) -> None:
    assert seed_local_users(LOCAL, factory) == len(LOCAL_USERS)
    assert seed_local_users(LOCAL, factory) == 0
    assert _count(factory) == len(LOCAL_USERS)
    assert _count(factory, UserOfficialLinkModel) == len(LOCAL_LINKS)


def test_VinculosCoerentesComOsExemplosDoContrato(factory) -> None:
    seed_local_users(LOCAL, factory)

    counts = PostgresUserLinkRepository(factory).count_by_properties(["property-1", "property-2"])

    # user-1, user-4 e user-7, e o convite do user-3; a property-2 so tem o do user-5.
    assert counts == {"property-1": (3, 1), "property-2": (0, 1)}
    assert LOCAL_LINKS[0] == ("user-1", "property-1", "sector-reception", "job-title-receptionist")


def test_PreencheONomeDeUsuarioDaCargaAnterior(factory) -> None:
    # Banco criado pela carga da TASK-USER-001, sem nome.
    with factory.begin() as session:
        session.add(UserModel(id="user-1", email="adriana.almeida@exemplo.com", status="active"))

    assert seed_local_users(LOCAL, factory) == len(LOCAL_USERS) - 1

    with factory() as session:
        user = session.get(UserModel, "user-1")
        assert (user.first_name, user.last_name) == ("Adriana", "Almeida")


def test_SoQuemConcluiuOAutocadastroTemNome() -> None:
    named = {status for user_id, _, status in LOCAL_USERS if user_id in LOCAL_NAMES}

    assert named == {UserStatus.ACTIVE, UserStatus.INACTIVE, UserStatus.BLOCKED}
    # O colaborador em cadastro pendente fica sem nome, como no contrato.
    assert UserStatus.REGISTRATION_PENDING in COLLABORATOR_STATUSES - named


def test_EmailJaExistenteComOutroIdNaoDerrubaACarga(factory) -> None:
    # Ex.: um usuario criado depois pela TASK-USER-005 com o e-mail de um da carga.
    email = LOCAL_USERS[0][1]
    with factory.begin() as session:
        session.add(UserModel(id="id-criado-depois", email=email, status=UserStatus.ACTIVE.value))

    assert seed_local_users(LOCAL, factory) == len(LOCAL_USERS) - 1
    assert _count(factory) == len(LOCAL_USERS)


@pytest.mark.parametrize("ambiente", ["test", "development", "production"])
def test_RecusaRodarForaDoAmbienteLocal(factory, ambiente: str) -> None:
    with pytest.raises(RuntimeError, match="SURA_ENV=local"):
        seed_local_users(UsersSettings(sura_env=ambiente), factory)

    assert _count(factory) == 0


def test_DadosSaoFicticiosECobremTodasAsSituacoes() -> None:
    emails = [email for _, email, _ in LOCAL_USERS]

    assert all(email.endswith(("@exemplo.com", "@sura.local")) for email in emails)
    assert all(email == email.lower() for email in emails)
    assert {status for _, _, status in LOCAL_USERS} == set(UserStatus)
    # Coerente com o exemplo de findUserIdentityByEmail no contrato.
    assert ("user-1", "adriana.almeida@exemplo.com", UserStatus.ACTIVE) in LOCAL_USERS


def test_UsuarioDeDesenvolvimentoRecebeOAdminSemDuplicar(factory) -> None:
    seed_local_users(LOCAL, factory)
    seed_local_users(LOCAL, factory)

    with factory() as session:
        links = session.execute(select(UserRoleModel.user_id, UserRoleModel.role_code)).all()

    assert sorted(links) == sorted(LOCAL_USER_ROLES)
    assert ("dev-user-local", "admin") in links


def test_CargosDosVinculosFicticiosTemPerfisSemDuplicar(factory) -> None:
    seed_local_users(LOCAL, factory)
    seed_local_users(LOCAL, factory)

    repository = PostgresJobTitleRolesRepository(factory)
    job_titles = {job_title_id for *_, job_title_id in LOCAL_LINKS}

    # Todo cargo usado nos vinculos tem perfil, para o convite copiar (ADR-030).
    assert {jt: repository.list_roles(jt) for jt in sorted(job_titles)} == {
        "job-title-cook": (RoleRef("cozinha", "Cozinha"),),
        "job-title-receptionist": (RoleRef("recepcao", "Recepção"),),
    }
    assert _count(factory, JobTitleRoleModel) == len(LOCAL_JOB_TITLE_ROLES)


def _register_manage_permission(factory) -> None:
    # No lugar do registro do catalogo de Estrutura Organizacional (TASK-ORG-020).
    with factory.begin() as session:
        session.add(
            PermissionModel(
                code=PROPERTY_MANAGER_PERMISSION,
                service="structures",
                description="Ser escolhido como responsavel de propriedade.",
                allowed_scopes=[],
                discontinued=False,
            )
        )


def _candidates(factory) -> list[str]:
    queries = PropertyManagerCandidateQueries(
        PostgresAuthorizationRepository(factory), env="local", logger=logging.getLogger("test")
    )
    return [candidate.user_id for candidate in queries.search(None, 50, "corr")]


def test_SemAPermissaoRegistradaPulaSoAConcessaoETerminaComSucesso(factory, capsys) -> None:
    assert seed_local_users(LOCAL, factory) == len(LOCAL_USERS)

    assert "rode antes o registro do catálogo de Estrutura Organizacional (TASK-ORG-020)" in (
        capsys.readouterr().out
    )
    assert MISSING_PERMISSION_MESSAGE.startswith("Carga inicial local:")
    # O resto da carga foi gravado: usuarios, perfis e vinculos de perfil.
    assert _count(factory) == len(LOCAL_USERS)
    assert _count(factory, UserRoleModel) == len(LOCAL_USER_ROLES)
    assert _count(factory, RolePermissionModel) == 0
    assert _candidates(factory) == []


def test_ComAPermissaoRegistradaConcedeSoAoPerfilDoCandidatoSemDuplicar(factory, capsys) -> None:
    _register_manage_permission(factory)

    seed_local_users(LOCAL, factory)
    seed_local_users(LOCAL, factory)

    assert "TASK-ORG-020" not in capsys.readouterr().out
    with factory() as session:
        grants = session.execute(
            select(
                RolePermissionModel.role_code,
                RolePermissionModel.permission_code,
                RolePermissionModel.scope,
            )
        ).all()
    assert grants == [("gerente-de-propriedade", PROPERTY_MANAGER_PERMISSION, None)]
    # user-8 pelo perfil e dev-user-local pelo `admin`; user-9 (recepcao) fica de fora.
    assert _candidates(factory) == ["dev-user-local", "user-8"]


def test_RepetirDepoisDoRegistroCompletaAConcessao(factory) -> None:
    seed_local_users(LOCAL, factory)
    _register_manage_permission(factory)

    assert seed_local_users(LOCAL, factory) == 0
    assert _candidates(factory) == ["dev-user-local", "user-8"]


def test_CargaNaoRecolocaPerfisTrocadosPelaSubstituicao(factory) -> None:
    seed_local_users(LOCAL, factory)
    repository = PostgresJobTitleRolesRepository(factory)
    repository.replace("job-title-receptionist", ["cozinha"])

    # O `users-api-carga` roda a cada `docker compose up`.
    seed_local_users(LOCAL, factory)

    assert repository.list_roles("job-title-receptionist") == (RoleRef("cozinha", "Cozinha"),)


def _register_tasks_permissions(factory) -> None:
    # No lugar do registro do catalogo de Tarefas (SPEC-035, T023).
    with factory.begin() as session:
        session.add_all(
            [
                PermissionModel(
                    code=code,
                    service="tasks",
                    description=code,
                    allowed_scopes=[],
                    discontinued=False,
                )
                for code in TASKS_PERMISSIONS
            ]
        )


def test_SemOCatalogoDeTarefasAvisaUmaVezSo(factory, capsys) -> None:
    seed_local_users(LOCAL, factory)

    assert capsys.readouterr().out.count(MISSING_TASKS_PERMISSION_MESSAGE) == 1


def test_ComOCatalogoDeTarefasTodosOsPerfisLocaisRecebemAsTresSemDuplicar(
    factory, capsys
) -> None:
    _register_tasks_permissions(factory)

    seed_local_users(LOCAL, factory)
    seed_local_users(LOCAL, factory)

    assert TASKS_PERMISSIONS == ("tasks.tasks.create", "tasks.tasks.read", "tasks.tasks.update")
    assert MISSING_TASKS_PERMISSION_MESSAGE not in capsys.readouterr().out
    with factory() as session:
        grants = session.execute(
            select(
                RolePermissionModel.role_code,
                RolePermissionModel.permission_code,
                RolePermissionModel.scope,
            ).where(RolePermissionModel.permission_code.in_(TASKS_PERMISSIONS))
        ).all()
    roles = {role_code for role_code, _ in LOCAL_ROLES}
    assert sorted(grants) == sorted(
        (role_code, code, None) for role_code in roles for code in TASKS_PERMISSIONS
    )
