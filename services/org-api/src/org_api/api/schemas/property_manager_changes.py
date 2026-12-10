"""Schemas HTTP das operacoes internas sobre os responsaveis (SPEC-013, T056), em
camelCase (ADR-010) e sem campos extras (ADR-011)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from org_api.domain.user_manager_change import (
    PrimaryManagerReplacement,
    UserManagerChange,
    UserManagerChangeKind,
)

_ID = Field(min_length=1, max_length=64)


class PrimaryManagerReplacementInput(BaseModel):
    """Item de `primaryManagers` (`PrimaryManagerReplacement`)."""

    model_config = ConfigDict(extra="forbid")

    propertyId: str = _ID
    userId: str = _ID


class UserPropertyManagerChangeInput(BaseModel):
    """Corpo de `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`."""

    model_config = ConfigDict(extra="forbid")

    userId: str = _ID
    kind: UserManagerChangeKind
    originPropertyId: str | None = Field(default=None, min_length=1, max_length=64)
    destinationPropertyId: str | None = Field(default=None, min_length=1, max_length=64)
    # SPEC-009, research D3: aceito so em `transfer`.
    destinationSectorId: str | None = Field(default=None, min_length=1, max_length=64)
    primaryManagers: list[PrimaryManagerReplacementInput] = Field(default_factory=list)
    requestedBy: str = _ID

    def to_domain(self) -> UserManagerChange:
        return UserManagerChange(
            user_id=self.userId,
            kind=self.kind,
            requested_by=self.requestedBy,
            origin_property_id=self.originPropertyId,
            destination_property_id=self.destinationPropertyId,
            destination_sector_id=self.destinationSectorId,
            primary_managers=tuple(
                PrimaryManagerReplacement(property_id=item.propertyId, user_id=item.userId)
                for item in self.primaryManagers
            ),
        )
