// Rótulos e cores de status de um cargo, compartilhados pelas telas do
// catálogo (TASK-ORG-013). O código interno (`code`) nunca aparece (RN-ORG-88).

import { JOB_TITLE_STATUS } from "@/services/job-titles/job-titles-service";
import { colors } from "@/theme";

const STATUS_PRESENTATION = Object.freeze({
  [JOB_TITLE_STATUS.ACTIVE]: Object.freeze({
    label: "Ativo",
    background: colors.status.successBackground,
    color: colors.status.successText,
  }),
  [JOB_TITLE_STATUS.INACTIVE]: Object.freeze({
    label: "Inativo",
    background: colors.status.neutralBackground,
    color: colors.status.neutralText,
  }),
});

/** Status desconhecido conta como inativo. */
export function getJobTitleStatusPresentation(status) {
  return (
    STATUS_PRESENTATION[status] ?? STATUS_PRESENTATION[JOB_TITLE_STATUS.INACTIVE]
  );
}

/**
 * Texto do bloqueio da inativação (CARG 03.2; seção 6.2 das Mensagens), com a
 * soma de ocupantes e convites de `JOB_TITLE_HAS_LINKED_USERS`.
 */
export function describeJobTitleInactivationBlock(details = {}) {
  const count = (details.linkedUsersCount ?? 0) + (details.pendingInvitationsCount ?? 0);

  if (count === 1) {
    return "Este cargo ainda tem 1 colaborador ou convite pendente. Transfira o colaborador ou cancele o convite antes de inativar.";
  }

  return `Este cargo ainda tem ${count} colaboradores ou convites pendentes. Transfira os colaboradores e cancele os convites antes de inativar.`;
}

/**
 * `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` (ADR-030). Sem texto no Conteúdo e
 * Mensagens: é provisório.
 */
export function describeJobTitleSubordinatesBlock(details = {}) {
  const count = details.subordinatesCount ?? 0;

  return count === 1
    ? "Este cargo ainda tem 1 cargo inferior ativo. Inative-o ou mude o cargo superior dele antes."
    : `Este cargo ainda tem ${count} cargos inferiores ativos. Inative-os ou mude o cargo superior deles antes.`;
}
