"""Conversao da avaliacao para o formato `OperationImpact` do contrato (SPEC-010, FR-017)."""

from __future__ import annotations

from typing import Any

from org_api.domain.operation_impact import OperationImpact


def present_operation_impact(impact: OperationImpact) -> dict[str, Any]:
    """`details` tem a forma do `details` do 409 da operacao, inclusive sem impedimento."""

    return {
        "blocked": impact.blocked,
        "code": impact.code,
        "details": dict(impact.details),
    }
