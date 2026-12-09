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

// Ativa e Inativa como no PROP 01. "Em implantação" não está desenhada: usa a
// escala amarela do Design System, no mesmo padrão claro/escuro.
const STATUS_COLORS = Object.freeze({
  [PROPERTY_STATUS.ACTIVE]: Object.freeze({
    background: colors.palette.green[50],
    color: colors.palette.green[900],
  }),
  [PROPERTY_STATUS.IMPLEMENTATION]: Object.freeze({
    background: colors.palette.yellow[50],
    color: colors.palette.yellow[900],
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
 * Texto no lugar do nome do responsável que o Serviço de Usuários não devolveu
 * (`PropertyManager.name` omitido, SPEC-013). Provisório, no padrão dos textos
 * de serviço indisponível da seção 4.2 das Mensagens.
 */
export const MANAGER_NAME_UNAVAILABLE = "Nome indisponível no momento.";

/** Aviso abaixo da lista do detalhe quando falta o nome de alguém (PROP 13.09). */
export const MANAGER_NAME_MISSING_NOTICE = "Não foi possível mostrar o nome de um responsável agora.";

/**
 * "cargo · propriedade" do vínculo oficial da pessoa, abaixo do nome (SPEC-013,
 * research D10; PROP 13.02, 13.03, 13.07 e 13.11). Só com os campos presentes,
 * sem o separador quando falta um deles; sem nenhum, `null`.
 *
 * @param {{ jobTitleName?: string, linkPropertyName?: string } | null | undefined} person
 */
export function formatManagerLink(person) {
  const parts = [person?.jobTitleName, person?.linkPropertyName].filter(Boolean);

  return parts.length > 0 ? parts.join(" · ") : null;
}

/** Nome do responsável, ou o aviso de indisponível. */
export function formatManagerName(manager) {
  return manager?.name || MANAGER_NAME_UNAVAILABLE;
}

/**
 * Responsáveis na ordem do detalhe: o principal primeiro e os adicionais na
 * ordem em que vieram (SPEC-013, FR-005).
 */
export function sortManagersForDisplay(managers) {
  const list = managers ?? [];

  return [...list.filter((manager) => manager.primary), ...list.filter((manager) => !manager.primary)];
}

/**
 * "Responsável: <nome>", com o principal, para o card da lista (SPEC-013,
 * FR-005). `null` na propriedade sem responsáveis ou sem o nome do principal:
 * o card omite a linha.
 */
export function describePrimaryManager(property) {
  const primary = (property?.managers ?? []).find((manager) => manager.primary);

  return primary?.name ? `Responsável: ${primary.name}` : null;
}

/**
 * Texto do bloqueio da inativação (`PROPERTY_HAS_LINKED_USERS`), com a soma de
 * usuários e convites pendentes (seção 5.5 da especificação). O plural é o do
 * frame PROP 03.2; o singular, o da seção 4.4 do Conteúdo e Mensagens.
 */
export function describeInactivationBlock(details = {}) {
  const total =
    (details.linkedUsersCount ?? 0) + (details.pendingInvitationsCount ?? 0);

  if (total === 1) {
    return "Esta propriedade ainda tem 1 usuário ativo ou convite pendente. Transfira ou inative o usuário, ou cancele o convite, antes de inativá-la.";
  }

  return `Esta propriedade ainda tem ${total} usuários ativos ou convites pendentes. Inative ou transfira esses vínculos antes de inativá-la.`;
}

// Campos editáveis da `Property`, na ordem do formulário, com o rótulo da tela.
const CHANGE_LABELS = Object.freeze([
  ["name", "Nome"],
  ["document", "CNPJ"],
  ["status", "Situação"],
  ["zipCode", "CEP"],
  ["stateCode", "UF"],
  ["city", "Cidade"],
  ["addressLine", "Logradouro"],
  ["managers", "Responsáveis"],
  ["phone", "Telefone"],
  ["email", "E-mail"],
  ["notes", "Observações"],
  ["photoFileId", "Foto"],
  ["photoDescription", "Descrição da foto"],
]);

/** Valor comparável de um campo; os responsáveis, por quem e quem é o principal. */
function comparableValue(property, field) {
  if (field === "managers") {
    return (property.managers ?? [])
      .map((manager) => `${manager.id}:${manager.primary ? 1 : 0}`)
      .join("|");
  }

  return String(property[field] ?? "");
}

/**
 * Rótulos dos campos que mudaram entre a versão editada e a recarregada depois
 * do HTTP 412 (seção 4.3 da especificação de UX/UI: mostrar o que mudou).
 * Campo ausente e campo vazio contam como iguais.
 */
export function describePropertyChanges(before, after) {
  if (!before || !after) return [];

  return CHANGE_LABELS.filter(
    ([field]) => comparableValue(before, field) !== comparableValue(after, field),
  ).map(([, label]) => label);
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
