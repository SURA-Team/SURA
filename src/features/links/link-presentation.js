import { colors } from "@/theme";
import { JOB_TITLE_WITHOUT_ROLES_LABEL } from "./link-messages";

// Selos dos cartões de Vínculos (VINC 02 e 03.1), com texto, para não depender
// só da cor (seção 8 da especificação).

const EDITABLE_BADGE = Object.freeze({
  label: "Pode editar",
  background: colors.status.successBackground,
  color: colors.status.successText,
});

const READ_ONLY_BADGE = Object.freeze({
  label: "Só consulta",
  background: colors.status.neutralBackground,
  color: colors.status.neutralText,
});

export function editabilityBadge(canEdit) {
  return canEdit ? EDITABLE_BADGE : READ_ONLY_BADGE;
}

/** Selo do cargo sem perfil na lista de Cargos (seção 6.1 das Mensagens). */
export const WITHOUT_ROLES_BADGE = Object.freeze({
  label: JOB_TITLE_WITHOUT_ROLES_LABEL,
  background: colors.status.warningBackground,
  color: colors.status.warningText,
});
