"""Modelos SQLAlchemy do users-api. Sem coluna de senha nem de hash (ADR-025)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from users_api.domain.user import UserIdentity, UserStatus
from users_api.infrastructure.database.base import Base


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    # Gravado em minusculas; a consulta compara de forma exata (contrato de Usuarios).
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    # Vem do autocadastro (`RegistrationInput`); ausente enquanto ele nao e concluido.
    first_name: Mapped[str | None] = mapped_column(Text)
    last_name: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    # Convite (TASK-USER-005). Sem FK em `invited_by`: o autor vem do token, e o registro
    # do convite nao pode depender de o autor continuar existindo.
    admission_date: Mapped[date | None] = mapped_column(Date)
    invited_by: Mapped[str | None] = mapped_column(String(64))
    invitation_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invitation_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Autocadastro (TASK-USER-021, FEAT-USER-013); nulos enquanto ele nao e concluido.
    # CPF unico entre os usuarios (`USER_CPF_ALREADY_IN_USE`).
    cpf: Mapped[str | None] = mapped_column(String(11), unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(Text)
    address_postal_code: Mapped[str | None] = mapped_column(String(8))
    address_street: Mapped[str | None] = mapped_column(Text)
    address_number: Mapped[str | None] = mapped_column(Text)
    address_complement: Mapped[str | None] = mapped_column(Text)
    address_district: Mapped[str | None] = mapped_column(Text)
    address_city: Mapped[str | None] = mapped_column(Text)
    address_state: Mapped[str | None] = mapped_column(String(2))
    # So a referencia ao arquivo do Servico de Arquivos (ADR-015).
    photo_file_id: Mapped[str | None] = mapped_column(String(64))
    # Data de nascimento, editavel em `updateMyProfile` (TASK-USER-032); opcional.
    birth_date: Mapped[date | None] = mapped_column(Date)
    registered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Janela do limite de recusas por CPF em uso no autocadastro (ADR-057, SPEC-017).
    # Sem o CPF recusado; deixam de ser lidas depois da conclusao.
    cpf_refusals_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    cpf_refusals_window_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    def to_domain(self) -> UserIdentity:
        return UserIdentity(user_id=self.id, email=self.email, status=UserStatus(self.status))


class UserOfficialLinkModel(Base):
    """Vinculo oficial do usuario: propriedade, setor e cargo, sempre completos.

    Os identificadores pertencem a Estrutura Organizacional (`OfficialLink`).
    """

    __tablename__ = "user_official_links"
    # Lista e contagem dos colaboradores de um setor numa propriedade (SPEC-009, D5).
    __table_args__ = (
        Index("ix_user_official_links_property_sector", "property_id", "sector_id"),
    )

    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), primary_key=True)
    property_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    # Indices da contagem e do cancelamento por setor e por cargo (SPEC-010, D12).
    sector_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    job_title_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)


class UserOfficialLinkHistoryModel(Base):
    """Vinculo oficial encerrado por transferencia (TASK-USER-017, FEAT-USER-005).

    O vinculo vigente continua em `user_official_links`, um por usuario; aqui fica o
    anterior, com a data e o autor do encerramento. `ended_by` nao tem FK, como
    `invited_by`: o autor vem do token.
    """

    __tablename__ = "user_official_link_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    property_id: Mapped[str] = mapped_column(String(64), nullable=False)
    sector_id: Mapped[str] = mapped_column(String(64), nullable=False)
    job_title_id: Mapped[str] = mapped_column(String(64), nullable=False)
    ended_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_by: Mapped[str | None] = mapped_column(String(64))


class UserInactivationModel(Base):
    """Inativacao do usuario (TASK-USER-002). Sem `revoked_at`, a revogacao das sessoes
    ainda nao foi confirmada pela Auth API, e o `id` e a chave idempotente da repeticao."""

    __tablename__ = "user_inactivations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class UserReactivationModel(Base):
    """Reativacao do usuario (SPEC-016, ADR-056). Sem `confirmed_at` e `superseded_at`, esta
    pendente, e o `id` e a chave idempotente da emissao na Auth API. A concluida e o
    historico funcional da reativacao (ADR-029). `requested_by` nao tem FK, como
    `invited_by`."""

    __tablename__ = "user_reactivations"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "idempotency_key", name="uq_user_reactivations_user_id_idempotency_key"
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    # Chave recebida do cliente; vale por usuario.
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    property_id: Mapped[str] = mapped_column(String(64), nullable=False)
    sector_id: Mapped[str] = mapped_column(String(64), nullable=False)
    job_title_id: Mapped[str] = mapped_column(String(64), nullable=False)
    requested_by: Mapped[str | None] = mapped_column(String(64))
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Outra chave substituiu esta pendente: ela nao conta como reativacao.
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)


class InvitationSendModel(Base):
    """Cada envio ou reenvio do convite (TASK-USER-005). Sem `completed_at`, a Auth API ou
    o e-mail de download ainda nao confirmaram, e o `id` e a chave idempotente da emissao
    da senha temporaria: a repeticao retoma o envio com a mesma chave (ADR-026)."""

    __tablename__ = "invitation_sends"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    requested_by: Mapped[str | None] = mapped_column(String(64))
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class InvitationEventModel(Base):
    """Historico do convite (TASK-USER-005): envio, reenvio, cancelamento e expiracao.

    Nunca guarda a senha temporaria (ADR-026). `actor_id` e nulo na expiracao, que o
    sistema detecta sem um autor.
    """

    __tablename__ = "invitation_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(64))
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class InvitationCancellationModel(Base):
    """Cancelamento do convite (TASK-USER-005). Sem `revoked_at`, a Auth API ainda nao
    confirmou a revogacao da senha temporaria, e o `id` e a chave idempotente da repeticao,
    como na inativacao (TASK-USER-002).

    `operation_key`, `reason` e a origem so existem no cancelamento em lote, pedido por
    Estrutura Organizacional (SPEC-010, D12); no individual, ficam nulos. A chave aparece
    uma vez por usuario, para a retomada nao duplicar o registro."""

    __tablename__ = "invitation_cancellations"
    __table_args__ = (
        Index(
            "ix_invitation_cancellations_operation_key_user_id",
            "operation_key",
            "user_id",
            unique=True,
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    requested_by: Mapped[str | None] = mapped_column(String(64))
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    operation_key: Mapped[str | None] = mapped_column(String(64))
    reason: Mapped[str | None] = mapped_column(String(64))
    origin_operation: Mapped[str | None] = mapped_column(String(64))
    origin_resource_type: Mapped[str | None] = mapped_column(String(32))
    origin_resource_id: Mapped[str | None] = mapped_column(String(255))


class RoleModel(Base):
    """Perfil de acesso, identificado pelo codigo estavel em minusculas (ADR-013)."""

    __tablename__ = "roles"

    code: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # Descricao opcional, informada no cadastro e na edicao (TASK-USER-032).
    description: Mapped[str | None] = mapped_column(Text)
    # `true` somente para o `admin` (ADR-030).
    protected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class PermissionModel(Base):
    """Permissao registrada por um servico. Descontinuada, nunca e apagada (ADR-030)."""

    __tablename__ = "permissions"

    code: Mapped[str] = mapped_column(String(150), primary_key=True)
    service: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    allowed_scopes: Mapped[list[Any]] = mapped_column(JSON, nullable=False)
    discontinued: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # `includedInAdmin`: falso deixa a permissao fora do acesso implicito do `admin`
    # (SPEC-002, ADR-054, item 5).
    included_in_admin: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )


class RolePermissionModel(Base):
    """Vinculo entre perfil e permissao, com o escopo da concessao, quando houver."""

    __tablename__ = "role_permissions"
    # Sem `NULLS NOT DISTINCT`, a concessao irrestrita (scope nulo) poderia repetir.
    __table_args__ = (
        UniqueConstraint(
            "role_code", "permission_code", "scope", postgresql_nulls_not_distinct=True
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code"), nullable=False)
    permission_code: Mapped[str] = mapped_column(ForeignKey("permissions.code"), nullable=False)
    scope: Mapped[str | None] = mapped_column(String(32), nullable=True)


class UserRoleModel(Base):
    """Vinculo entre usuario e perfil, fonte dos perfis no login (ADR-030)."""

    __tablename__ = "user_roles"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code"), primary_key=True)


class JobTitleRoleModel(Base):
    """Perfil de um cargo, modelo copiado no convite (ADR-030, TASK-USER-010).

    O cargo pertence a Estrutura Organizacional: aqui fica so o identificador dele.
    """

    __tablename__ = "job_title_roles"

    job_title_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code"), primary_key=True)

class NotificationOutboxModel(Base):
    """Pedido de envio de aviso ao Servico de Notificacoes (SPEC-040, D3).

    Gravado na transacao do fato e apagado quando o 202 chega. Guarda dado pessoal (o
    e-mail do convidado) so enquanto o pedido nao e aceito; o que tem mais de 30 dias e
    apagado pela rotina.
    """

    __tablename__ = "notification_outbox"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    # A mesma em toda repeticao: o Servico de Notificacoes devolve `duplicate`.
    event_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    # O `NotificationEvent` pronto, conforme o contrato de Notificacoes.
    event: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False
    )
    attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    # So o codigo do erro, sem conteudo.
    last_error: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
