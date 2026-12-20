from __future__ import annotations

from datetime import UTC, datetime

from auth_api.domain.audit import (
    AUDIT_EVENT_RESOURCE_TYPES,
    SENSITIVE_AUDIT_METADATA_KEYS,
    AuditCategory,
    AuditEvent,
    AuditEventType,
    AuditResourceType,
    audit_category,
    audit_resource_type,
)


def test_TodoTipoDeEventoTemTipoDeRecurso() -> None:
    # TASK-AUTH-021, criterio 3: um tipo novo no catalogo sem recurso quebra este teste.
    assert set(AUDIT_EVENT_RESOURCE_TYPES) == set(AuditEventType)
    assert audit_resource_type(AuditEventType.LOGIN_FAILED) == AuditResourceType.SESSION
    assert audit_resource_type(AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED) == AuditResourceType.ROUTE


def test_ReprMostraRecursoECorrelacao() -> None:
    event = AuditEvent(
        event_id="audit-002",
        event_type=AuditEventType.SESSION_REVOKED,
        resource_type=AuditResourceType.SESSION,
        resource_id="session-002",
        correlation_id="corr-002",
    )

    assert "session-002" in repr(event)
    assert "corr-002" in repr(event)


def test_AuditEventRegistraDadosEstruturadosSemCredenciais() -> None:
    created_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    event = AuditEvent(
        event_id="audit-001",
        event_type=AuditEventType.LOGIN_SUCCEEDED,
        user_id="user-001",
        session_id="session-001",
        reason="ok",
        success=True,
        metadata={"flow": "login"},
        created_at=created_at,
    )

    assert event.event_id == "audit-001"
    assert event.event_type == AuditEventType.LOGIN_SUCCEEDED
    assert event.user_id == "user-001"
    assert event.session_id == "session-001"
    assert event.success is True
    assert event.created_at == created_at
    assert "password" not in repr(event)
    assert "refresh-token-bruto" not in repr(event)


def test_AuditEventReprEStrNaoExpoemMetadataSensivel() -> None:
    event = AuditEvent(
        event_id="audit-sensitive",
        event_type=AuditEventType.LOGIN_FAILED,
        metadata={
            "password": "senha-secreta",
            "RefreshToken": "refresh-token-bruto",
            "token_hash": "hash-sensivel",
        },
    )

    assert "senha-secreta" not in repr(event)
    assert "refresh-token-bruto" not in repr(event)
    assert "hash-sensivel" not in repr(event)
    assert "senha-secreta" not in str(event)
    assert "refresh-token-bruto" not in str(event)
    assert "hash-sensivel" not in str(event)



# --- SPEC-003, T005: bloqueio e desbloqueio do login -----------------------------------


def test_EventosDeBloqueioEDesbloqueioDoLogin() -> None:
    from auth_api.domain.audit import (
        LOGIN_BLOCKED_REASON_INVALID_ATTEMPTS,
        LOGIN_FAILED_REASON_BLOCKED,
        LOGIN_LOCKOUT_BLOCKED_UNTIL_METADATA_KEY,
        LOGIN_UNBLOCKED_REASON_EXPIRED,
        LOGIN_UNBLOCKED_REASON_PASSWORD_RESET,
        AuditCategory,
        audit_category,
    )

    assert AuditEventType.LOGIN_BLOCKED.value == "loginBlocked"
    assert AuditEventType.LOGIN_UNBLOCKED.value == "loginUnblocked"
    # O bloqueio e da identidade: o recurso e o usuario, vazio quando a identidade nao existe.
    assert audit_resource_type(AuditEventType.LOGIN_BLOCKED) == AuditResourceType.USER
    assert audit_resource_type(AuditEventType.LOGIN_UNBLOCKED) == AuditResourceType.USER
    assert audit_category(AuditEventType.LOGIN_BLOCKED) == AuditCategory.SECURITY
    assert audit_category(AuditEventType.LOGIN_UNBLOCKED) == AuditCategory.SECURITY
    # Valores do data-model.md da SPEC-003 (secao "Eventos de auditoria novos") e do R4.
    assert LOGIN_FAILED_REASON_BLOCKED == "blocked"
    assert LOGIN_BLOCKED_REASON_INVALID_ATTEMPTS == "invalidAttempts"
    assert LOGIN_UNBLOCKED_REASON_PASSWORD_RESET == "passwordReset"
    assert LOGIN_UNBLOCKED_REASON_EXPIRED == "expired"
    assert LOGIN_LOCKOUT_BLOCKED_UNTIL_METADATA_KEY == "blockedUntil"


def test_EventosDeBloqueioNaoAceitamEmail() -> None:
    from dataclasses import fields

    from auth_api.domain.audit import SENSITIVE_AUDIT_METADATA_KEYS

    # Nenhum campo do evento guarda e-mail, e o e-mail e descartado dos metadados.
    assert not any("email" in campo.name for campo in fields(AuditEvent))
    assert "email" in SENSITIVE_AUDIT_METADATA_KEYS


def test_BloqueioSemIdentidadeExistenteFicaSemUsuario() -> None:
    event = AuditEvent(
        event_id="audit-003",
        event_type=AuditEventType.LOGIN_BLOCKED,
        reason="invalidAttempts",
        success=False,
        metadata={"blockedUntil": "2026-12-04T12:05:00+00:00"},
        resource_type=AuditResourceType.USER,
    )

    assert event.user_id is None
    assert event.resource_id is None
    assert "blockedUntil" not in repr(event)


def test_ServiceTokenDeniedNoCatalogoDeSeguranca() -> None:
    # SPEC-004, FR-016; data-model.md, `Evento de auditoria serviceTokenDenied`.
    assert AuditEventType.SERVICE_TOKEN_DENIED.value == "serviceTokenDenied"
    assert AuditResourceType.SERVICE.value == "service"
    assert audit_resource_type(AuditEventType.SERVICE_TOKEN_DENIED) == AuditResourceType.SERVICE
    assert audit_category(AuditEventType.SERVICE_TOKEN_DENIED) == AuditCategory.SECURITY


def test_ChavesDoSegredoDeServicoSaoSensiveis() -> None:
    # SPEC-004, SC-006: o segredo do servico nunca entra no evento.
    assert {"servicesecret", "service_secret", "client_secret"} <= SENSITIVE_AUDIT_METADATA_KEYS


def test_ReprDoServiceTokenDeniedNaoExpoeOSegredo() -> None:
    event = AuditEvent(
        event_id="audit-servico",
        event_type=AuditEventType.SERVICE_TOKEN_DENIED,
        resource_type=AuditResourceType.SERVICE,
        resource_id="usuarios",
        reason="invalidSecret",
        success=False,
        metadata={"serviceSecret": "segredo-do-servico-com-32-caracteres"},
    )

    assert "usuarios" in repr(event)
    assert "segredo-do-servico-com-32-caracteres" not in repr(event)
