"""Modelo SQLAlchemy do catalogo de cargos.

Os dados de cargo vivem so no banco de Estrutura Organizacional (ADR-001). O codigo e
a chave de comparacao do nome sao unicos na tabela, o que tambem protege essas duas
regras contra cadastros simultaneos (`RN-ORG-78`, `RN-ORG-81` e `RN-ORG-110`).
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus
from org_api.infrastructure.database.base import Base

# No PostgreSQL o codigo sai desta sequence, que nunca devolve um numero ja usado.
JOB_TITLE_CODE_SEQUENCE_NAME = "job_titles_code_seq"


class JobTitleModel(Base):
    """Tabela de cargos."""

    __tablename__ = "job_titles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    name_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    # Arvore de cargos (ADR-030, TASK-USER-017); nulo no topo.
    parent_job_title_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("job_titles.id", ondelete="SET NULL", name="fk_job_titles_parent_job_title_id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    @classmethod
    def create(cls, job_title: JobTitle) -> JobTitleModel:
        model = cls(
            id=job_title.job_title_id,
            code=job_title.code,
            created_at=job_title.created_at,
        )
        model.update_from_domain(job_title)
        return model

    def update_from_domain(self, job_title: JobTitle) -> None:
        self.name = job_title.data.name
        self.name_key = job_title.name_key
        self.description = job_title.data.description
        self.status = job_title.status.value
        self.parent_job_title_id = job_title.parent_job_title_id
        self.updated_at = job_title.updated_at

    def to_domain(self) -> JobTitle:
        return JobTitle(
            job_title_id=self.id,
            code=self.code,
            data=JobTitleData(name=self.name, description=self.description),
            status=JobTitleStatus(self.status),
            created_at=_ensure_aware_utc(self.created_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            parent_job_title_id=self.parent_job_title_id,
        )


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
