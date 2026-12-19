"""Caso de uso `getTeamPanel`: o Painel da equipe (SPEC-038, T018 e T035; D4, D8, D9 e D12).

A equipe vem de `TeamScope`, a cada pedido. Os indicadores e as contagens de cada pessoa
saem do banco do `tasks-api`, so sobre as tarefas atribuidas a equipe por outras pessoas:
nunca o lembrete, a devolvida nem a excluida (FR-003). O dia e a hora locais sao os do fuso
`TASKS_TIME_ZONE`, como no atraso (SPEC-036, D11).

Cada pessoa vem com o nome, o cargo e a foto, que degradam com Estrutura ou Arquivos fora do
ar (ADR-015), e sem ordem por desempenho: a ordem e pelo nome (FR-005). `canAssign` diz se a
pessoa e da mesma propriedade do gestor (FR-007).
"""

from __future__ import annotations

import time as clock
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from tasks_api.application.create_task import utc_now
from tasks_api.application.job_title_names import lookup_job_title_names
from tasks_api.application.photo_url_batch import issue_photo_urls
from tasks_api.application.ports.job_titles import JobTitles
from tasks_api.application.ports.managed_units import ManagedUnitRef
from tasks_api.application.ports.photo_urls import PhotoUrls
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.ports.team_log import TeamLog, TeamLogEntry
from tasks_api.application.team_scope import MAX_TEAM_MEMBERS, TeamScope
from tasks_api.domain.my_tasks import COMPLETED_WINDOW
from tasks_api.domain.permissions import Principal
from tasks_api.domain.team_indicators import (
    TeamIndicators,
    concluded_on_time,
    on_time_percent,
)


@dataclass(frozen=True, slots=True)
class TeamMemberView:
    id: str
    name: str
    open_count: int
    overdue_count: int
    can_assign: bool
    property_name: str
    job_title_name: str | None = None
    photo_url: str | None = None


@dataclass(frozen=True, slots=True)
class TeamPanelView:
    indicators: TeamIndicators
    units: tuple[ManagedUnitRef, ...]
    members: tuple[TeamMemberView, ...]
    generated_at: datetime


class GetTeamPanel:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        team: TeamScope,
        job_titles: JobTitles,
        photos: PhotoUrls,
        team_log: TeamLog,
        *,
        time_zone: str,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._team = team
        self._job_titles = job_titles
        self._photos = photos
        self._log = team_log
        self._time_zone = time_zone
        self._now = now

    def __call__(
        self,
        principal: Principal,
        *,
        property_id: str | None,
        sector_id: str | None,
        access_token: str | None,
        correlation_id: str | None,
    ) -> TeamPanelView:
        manager_id = principal.user_id
        assert manager_id is not None, "get_principal recusa o token sem usuario"

        team = self._team.team(
            manager_id, correlation_id, property_id=property_id, sector_id=sector_id
        )
        # Quem ainda nao tem nome (autocadastro nao concluido) fica fora: o contrato o exige.
        named = [member for member in team.members if member.entry.name]
        # Os indicadores contam a equipe inteira; so a lista para em 200 pessoas (D9).
        member_ids = [member.entry.id for member in named]
        members = named[:MAX_TEAM_MEMBERS]

        now = self._now()
        local = now.astimezone(ZoneInfo(self._time_zone))
        started = clock.perf_counter()
        with self._unit_of_work() as repos:
            counts = repos.tasks.team_open_counts(
                member_ids,
                today=local.date(),
                now_time=local.time().replace(second=0, microsecond=0),
            )
            completed = repos.tasks.team_completed_since(member_ids, now - COMPLETED_WINDOW)
        db_ms = round((clock.perf_counter() - started) * 1000)

        with_due = [row for row in completed if row[0] is not None]
        on_time = sum(
            concluded_on_time(due_date, due_time, completed_at, self._time_zone)
            for due_date, due_time, completed_at in with_due
            if due_date is not None
        )
        indicators = TeamIndicators(
            open=sum(opened for opened, _ in counts.values()),
            overdue=sum(overdue for _, overdue in counts.values()),
            completed_last_30_days=len(completed),
            on_time_percent=on_time_percent(on_time, len(with_due)),
        )

        started = clock.perf_counter()
        job_titles = lookup_job_title_names(
            self._job_titles,
            [member.entry.job_title_id for member in members if member.entry.job_title_id],
            correlation_id,
        )
        photos = issue_photo_urls(
            self._photos,
            [member.entry.photo_file_id for member in members if member.entry.photo_file_id],
            access_token,
            correlation_id,
        )
        people_ms = round((clock.perf_counter() - started) * 1000)

        view = TeamPanelView(
            indicators=indicators,
            units=team.units,
            members=tuple(
                TeamMemberView(
                    id=member.entry.id,
                    name=member.entry.name or "",
                    open_count=counts.get(member.entry.id, (0, 0))[0],
                    overdue_count=counts.get(member.entry.id, (0, 0))[1],
                    can_assign=member.can_assign,
                    property_name=member.property_name,
                    job_title_name=job_titles.get(member.entry.job_title_id or ""),
                    photo_url=photos.get(member.entry.photo_file_id or ""),
                )
                for member in members
            ),
            generated_at=now,
        )
        self._log.record(
            TeamLogEntry(
                operation="getTeamPanel",
                units=len(team.units),
                members=len(members),
                correlation_id=correlation_id,
                latencies_ms={
                    **team.latencies_ms,
                    "database": db_ms,
                    "job-titles-and-photos": people_ms,
                },
            )
        )
        return view
