"""Entradas e saidas das conversas, em camelCase (ADR-010), como no contrato de Chat.

Os campos opcionais ausentes nao vao na resposta (`additionalProperties: false` e campos
"ausentes" no contrato, em vez de nulos).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from pydantic import (
    AwareDatetime,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
)

from chat_api.api.validation import StrictModel
from chat_api.application.conversation_queries import (
    DEFAULT_LIMIT,
    MAX_LIMIT,
    ConversationView,
    PropertyView,
)
from chat_api.application.profile_resolver import ChatProfile

IdentifierStr = Annotated[str, StringConstraints(min_length=1, max_length=64)]


class ConversationListQuery(StrictModel):
    cursor: Annotated[str, StringConstraints(min_length=1, max_length=512)] | None = None
    limit: int = Field(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)


class DirectConversationInput(StrictModel):
    """`DirectConversationInput`: o colega, que nao pode ser o proprio colaborador."""

    userId: IdentifierStr


class DirectoryQuery(StrictModel):
    search: Annotated[str, StringConstraints(min_length=2, max_length=100)] | None = None
    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=100)


class MemberSyncInput(StrictModel):
    """`MemberSyncInput`: os tres campos sao obrigatorios; `propertyId` pode ser nulo."""

    status: Literal["active", "inactive"]
    propertyId: IdentifierStr | None
    effectiveAt: AwareDatetime

    @field_validator("propertyId")
    @classmethod
    def _inactive_without_property(cls, value: str | None, info: ValidationInfo) -> str | None:
        # O erro aponta `propertyId`, sem ecoar o valor (ADR-011).
        if info.data.get("status") == "inactive" and value is not None:
            raise ValueError("Colaborador inativo nao tem propriedade.")
        return value


def present_conversation(view: ConversationView) -> dict[str, Any]:
    body: dict[str, Any] = {
        "id": view.id,
        "type": view.type.value,
        "readOnly": view.read_only,
        "lastActivityAt": _datetime(view.last_activity_at),
        "viewer": {
            "role": view.viewer.role.value,
            "canPublish": view.viewer.can_publish,
            "canManageParticipants": view.viewer.can_manage_participants,
            "canLeave": view.viewer.can_leave,
        },
    }
    if view.channel_kind is not None:
        body["channelKind"] = view.channel_kind.value
    if view.name is not None:
        body["name"] = view.name
    if view.counterpart is not None:
        body["counterpart"] = present_profile(view.counterpart)
    if view.property is not None:
        body["property"] = _present_property(view.property)
    if view.created_at is not None:
        body["createdAt"] = _datetime(view.created_at)
    if view.participants_count is not None:
        body["participantsCount"] = view.participants_count
    if view.owner is not None:
        body["owner"] = present_profile(view.owner)
    return body


def present_profile(profile: ChatProfile) -> dict[str, Any]:
    """`ChatProfile`: so nome, foto, cargo e propriedade; nunca contato (FR-003)."""

    body: dict[str, Any] = {"id": profile.id, "name": profile.name, "status": profile.status}
    if profile.photo_url is not None:
        body["photoUrl"] = profile.photo_url
    if profile.job_title is not None:
        body["jobTitle"] = {"id": profile.job_title.id, "name": profile.job_title.name}
    if profile.property is not None:
        body["property"] = {"id": profile.property.id, "name": profile.property.name}
    return body


def _present_property(view: PropertyView) -> dict[str, Any]:
    body: dict[str, Any] = {"id": view.id}
    if view.name is not None:
        body["name"] = view.name
    if view.status is not None:
        body["status"] = view.status
    return body


def _datetime(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
