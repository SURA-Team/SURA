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

// Selos dos cartões da tela de tipos revisada (VINC 02 da página REVIEW TELAS;
// TASK-ORG-045): com o lápis ou o cadeado e as cores do frame. O cinza do
// fundo de "Só consulta" (#F1F2F4) não tem token; o grey 100 é o mais próximo.
const TYPE_EDITABLE_BADGE = Object.freeze({
  ...EDITABLE_BADGE,
  icon: "pencil",
  background: colors.palette.green[50],
  color: colors.palette.green[800],
});

const TYPE_READ_ONLY_BADGE = Object.freeze({
  ...READ_ONLY_BADGE,
  icon: "lock",
  background: colors.palette.grey[100],
  color: colors.palette.grey[500],
});

/** "Pode editar" ou "Só consulta" no cartão do tipo de vínculo (VINC 02 e 03.1). */
export function typeEditabilityBadge(canEdit) {
  return canEdit ? TYPE_EDITABLE_BADGE : TYPE_READ_ONLY_BADGE;
}

// "Só ver" no cartão do tipo de propriedade (VINC 08.02). O menu de Vínculos
// continua com "Só consulta" (D16 da pesquisa da SPEC-008).
const PROPERTY_TYPE_VIEW_ONLY_BADGE = Object.freeze({ ...TYPE_READ_ONLY_BADGE, label: "Só ver" });

/** "Pode editar" ou "Só ver" no cartão do tipo de propriedade (VINC 08.01 e 08.02). */
export function propertyTypeEditabilityBadge(canEdit) {
  return canEdit ? TYPE_EDITABLE_BADGE : PROPERTY_TYPE_VIEW_ONLY_BADGE;
}

/** Selo do cargo sem perfil na lista de Cargos (seção 6.1 das Mensagens). */
export const WITHOUT_ROLES_BADGE = Object.freeze({
  label: JOB_TITLE_WITHOUT_ROLES_LABEL,
  background: colors.status.warningBackground,
  color: colors.status.warningText,
});
