import {
  maskDocument,
  maskPhone,
  maskZipCode,
} from "@/features/properties/property-form-model";
import {
  PROPERTY_STATUS,
  PROPERTY_STATUS_LABELS,
} from "@/services/properties/properties-service";
import { colors } from "@/theme";

// Ativa e Inativa, as únicas situações da propriedade, como no PROP 01 (ADR-037).
const STATUS_COLORS = Object.freeze({
  [PROPERTY_STATUS.ACTIVE]: Object.freeze({
    background: colors.palette.green[50],
    color: colors.palette.green[900],
  }),
  [PROPERTY_STATUS.INACTIVE]: Object.freeze({
    background: colors.palette.grey[200],
    color: colors.palette.grey[700],
  }),
});

// Rótulos dos frames do Figma ("Hotel" e "Sede").
const TYPE_LABELS = Object.freeze({
  headquarters: "Sede",
  hotel: "Hotel",
});

export function getPropertyStatusPresentation(status) {
  const safeStatus = PROPERTY_STATUS_LABELS[status]
    ? status
    : PROPERTY_STATUS.INACTIVE;

  return {
    label: PROPERTY_STATUS_LABELS[safeStatus],
    ...STATUS_COLORS[safeStatus],
  };
}

export function getPropertyTypeLabel(type) {
  return TYPE_LABELS[type] ?? "Tipo não informado";
}

// O contrato guarda CNPJ, CEP e telefone só com dígitos; a máscara é da tela.
export const formatDocument = maskDocument;
export const formatZipCode = maskZipCode;
export const formatPhone = maskPhone;

/**
 * "<n> colaboradores", "1 colaborador" ou "Nenhum colaborador".
 *
 * `null` quando a contagem não veio: o Serviço de Usuários pode estar fora e a
 * tela omite a quantidade (FEAT-ORG-001 e decisão D8 da TASK-ORG-008).
 */
export function formatCollaboratorsCount(count) {
  if (typeof count !== "number") return null;
  if (count === 0) return "Nenhum colaborador";
  return count === 1 ? "1 colaborador" : `${count} colaboradores`;
}

/** Texto no lugar da contagem quando o Serviço de Usuários não responde. */
export const COLLABORATORS_UNAVAILABLE =
  "Quantidade de colaboradores indisponível no momento.";

/**
 * Texto do bloqueio da inativação (`PROPERTY_HAS_LINKED_USERS`, PROP 03.2): os
 * usuários de `details.linkedUsersCount` e, separados, os convites pendentes de
 * `details.effects.pendingInvitationsCount`, como no contrato (SPEC-005, D9;
 * seção 4.4 das Mensagens). Sem `details.effects`, como antes da SPEC-010, só
 * os usuários.
 */
export function describeInactivationBlock(details = {}) {
  const users = details.linkedUsersCount ?? 0;
  const invitations = details.effects?.pendingInvitationsCount ?? 0;
  const usersText =
    users === 1
      ? "Esta propriedade ainda tem 1 usuário ativo. Transfira ou inative esse usuário antes de inativá-la."
      : `Esta propriedade ainda tem ${users} usuários ativos. Transfira ou inative esses usuários antes de inativá-la.`;

  // Os convites não bloqueiam: são os que a inativação cancelaria, e o
  // complemento só aparece com algum (DOC-066; seção 4.4 das Mensagens).
  if (invitations === 0) return usersText;

  const invitationsText =
    invitations === 1
      ? "Na inativação, 1 convite pendente será cancelado, e quem o enviou será avisado."
      : `Na inativação, ${invitations} convites pendentes serão cancelados, e quem enviou cada um será avisado.`;

  return `${usersText}\n\n${invitationsText}`;
}

// PENDENTE UX/UI (SPEC-005, FR-021): texto provisório do valor vazio em
// "Ver alterações".
export const EMPTY_CHANGE_VALUE = "(vazio)";

// Campos comparados em "Ver alterações", na ordem da tela, com o rótulo e a
// formatação de cada um. A situação fica de fora: a edição não a muda (D10).
const CHANGE_FIELDS = Object.freeze([
  ["name", "Nome"],
  ["document", "CNPJ", formatDocument],
  ["zipCode", "CEP", formatZipCode],
  ["stateCode", "Estado"],
  ["city", "Cidade"],
  ["addressLine", "Endereço"],
  ["managerId", "Responsável"],
  ["phone", "Telefone", formatPhone],
  ["email", "E-mail"],
  ["notes", "Observações"],
  ["photoFileId", "Foto"],
  ["photoDescription", "Descrição da foto"],
]);

function describeChange(field, label, before, after, format, states) {
  if (field === "photoFileId") return { field, label, summary: "Foto alterada" };

  if (field === "managerId") {
    // O responsável aparece pelo nome; sem ele, só que mudou.
    if (!before.managerName || !after.managerName) {
      return { field, label, summary: "Responsável alterado" };
    }
    return { field, label, before: before.managerName, after: after.managerName };
  }

  const show = (version) => {
    const value = String(version[field] ?? "");
    if (!value) return EMPTY_CHANGE_VALUE;
    if (field === "stateCode") {
      return states?.find((option) => option.value === value)?.label ?? value;
    }
    return format ? format(value) : value;
  };

  return { field, label, before: show(before), after: show(after) };
}

/**
 * Campos em que a versão aberta difere da atual, relida depois do HTTP 412,
 * com o valor anterior e o novo formatados como na tela: `{ field, label,
 * before, after }`, ou `{ field, label, summary }` para a foto e para o
 * responsável sem nome (SPEC-005, D10; seção 2 das regras do aplicativo).
 * Campo ausente e campo vazio contam como iguais. `states` são as opções do
 * formulário, para o rótulo do estado.
 */
export function describePropertyChanges(before, after, { states } = {}) {
  if (!before || !after) return [];

  return CHANGE_FIELDS.filter(
    ([field]) => String(before[field] ?? "") !== String(after[field] ?? ""),
  ).map(([field, label, format]) => describeChange(field, label, before, after, format, states));
}

/** "Tipo • Cidade, Estado", e a situação ao fim quando pedida. */
export function formatPropertyMeta(property, { withStatus = false } = {}) {
  return [
    getPropertyTypeLabel(property.type),
    [property.city, property.state].filter(Boolean).join(", "),
    withStatus ? PROPERTY_STATUS_LABELS[property.status] : null,
  ]
    .filter(Boolean)
    .join(" • ");
}

/** Data de um `occurredAt` ISO 8601 em "dd/mm/aaaa", no fuso do aparelho. */
export function formatDate(isoDate) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  return new Intl.DateTimeFormat("pt-BR").format(date);
}

/** "Hoje, 14:32", "Ontem, 16:45" ou "08 ago, 09:21". */
export function formatRelativeDateTime(isoDate, now = new Date()) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  const time = new Intl.DateTimeFormat("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
  const startOfDay = (value) =>
    new Date(value.getFullYear(), value.getMonth(), value.getDate()).getTime();
  const days = Math.round((startOfDay(now) - startOfDay(date)) / 86400000);

  if (days === 0) return `Hoje, ${time}`;
  if (days === 1) return `Ontem, ${time}`;

  const day = String(date.getDate()).padStart(2, "0");
  const month = new Intl.DateTimeFormat("pt-BR", { month: "short" })
    .format(date)
    .replace(".", "");

  return `${day} ${month}, ${time}`;
}
