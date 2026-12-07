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
 * "Atualizado em DD/MM/AAAA" a partir de `updatedAt`, no fuso do aparelho; sem
 * `updatedAt` ou com valor inválido, vazio, e a tela não mostra a linha
 * (SPEC-007, D11; data-model.md, 2.2).
 */
export function formatJobTitleUpdatedAt(updatedAt) {
  if (!updatedAt) return "";
  const date = new Date(updatedAt);
  if (Number.isNaN(date.getTime())) return "";

  const pad = (value) => String(value).padStart(2, "0");
  return `Atualizado em ${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()}`;
}

// PENDENTE UX/UI (SPEC-007, plano, "Pendências", item 7): os complementos de
// convites e de cargos inferiores da seção 6.2 das Mensagens ainda esperam a
// validação da TASK-UX-022.

/**
 * Texto do bloqueio da inativação (CARG 03.2; seção 6.2 das Mensagens): a
 * mensagem com `details.linkedUsersCount` e os complementos de
 * `details.effects`, cada um só quando a contagem é maior que zero. O dos
 * cargos inferiores muda conforme o cargo tem cargo superior
 * (`parentJobTitleId`) ou está no topo (SPEC-007, D12).
 */
export function describeJobTitleInactivationBlock(details = {}, { hasParent = false } = {}) {
  const users = details.linkedUsersCount ?? 0;
  const invitations = details.effects?.pendingInvitationsCount ?? 0;
  const subordinates = details.effects?.subordinatesCount ?? 0;
  const parts = [
    users === 1
      ? "Este cargo ainda tem 1 colaborador. Transfira esse colaborador para outro cargo antes de inativá-lo."
      : `Este cargo ainda tem ${users} colaboradores. Transfira esses colaboradores para outro cargo antes de inativá-lo.`,
  ];

  if (invitations === 1) {
    parts.push(
      "Na inativação, 1 convite pendente para o cargo será cancelado, e quem o enviou será avisado.",
    );
  } else if (invitations > 1) {
    parts.push(
      `Na inativação, ${invitations} convites pendentes para o cargo serão cancelados, e quem enviou cada um será avisado.`,
    );
  }

  if (subordinates > 0) {
    const destination = hasParent
      ? "a ficar abaixo do cargo superior dele"
      : "ao topo da hierarquia";
    parts.push(
      subordinates === 1
        ? `Na inativação, 1 cargo diretamente abaixo deste passa ${destination}.`
        : `Na inativação, ${subordinates} cargos diretamente abaixo deste passam ${destination}.`,
    );
  }

  return parts.join("\n\n");
}
