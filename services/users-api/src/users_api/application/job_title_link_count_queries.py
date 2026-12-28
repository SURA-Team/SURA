"""Contagens e previa de colaboradores por cargo (SPEC-011, D1 e D6).

`countJobTitleUserLinks` e `listJobTitleUserPreviews`, consumidas por Estrutura
Organizacional. So leitura.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from users_api.application.permission_checks import require_unrestricted, resolve_reach
from users_api.application.ports.official_link import OfficialLinkRepository
from users_api.application.ports.user_link_repository import UserLinkRepository
from users_api.domain.permissions import LINKS_READ, USERS_READ, Principal
from users_api.domain.user import JobTitleLinkCount, UserPreview


@dataclass(frozen=True, slots=True)
class JobTitlePreviewResult:
    items: tuple[UserPreview, ...]
    # Nulo com o alcance restrito: o total somaria propriedades fora dele (ADR-007).
    total_count: int | None


class JobTitleLinkCountQueries:
    def __init__(self, repository: UserLinkRepository, links: OfficialLinkRepository) -> None:
        self._repository = repository
        self._links = links

    def count(
        self,
        principal: Principal,
        job_title_ids: Sequence[str],
        sector_id: str | None = None,
    ) -> dict[str, JobTitleLinkCount]:
        """Um item por cargo distinto, na ordem recebida; sem colaborador, zeros.

        A contagem soma as propriedades da rede, por isso exige `users.links.read` sem
        escopo (DEC-067 q3).
        """

        require_unrestricted(principal, LINKS_READ)

        unique_ids = list(dict.fromkeys(job_title_ids))
        counts = self._repository.count_by_job_titles(unique_ids, sector_id)

        return {
            job_title_id: counts.get(job_title_id, JobTitleLinkCount(0, 0))
            for job_title_id in unique_ids
        }

    def previews(
        self, principal: Principal, job_title_id: str, limit: int
    ) -> JobTitlePreviewResult:
        """So as pessoas no alcance de `users.users.read`; o total, so sem escopo."""

        reach = resolve_reach(principal, USERS_READ, self._links)
        items = self._repository.preview_by_job_title(job_title_id, limit, reach)
        if not reach.unrestricted:
            return JobTitlePreviewResult(items, None)

        count = self._repository.count_by_job_titles([job_title_id]).get(job_title_id)

        return JobTitlePreviewResult(items, count.linked_users_count if count else 0)
