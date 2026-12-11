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

/**
 * Aviso no resumo do detalhe quando o Serviço de Usuários não responde: a
 * contagem aparece como "—" (PROP 05.16).
 */
export const COLLABORATORS_UNAVAILABLE =
  "A quantidade de colaboradores está indisponível agora. O restante da tela funciona normalmente.";

/**
 * Texto no lugar do nome do responsável que o Serviço de Usuários não devolveu
 * (`PropertyManager.name` omitido, SPEC-013). Provisório, no padrão dos textos
 * de serviço indisponível da seção 4.2 das Mensagens.
 */
export const MANAGER_NAME_UNAVAILABLE = "Nome indisponível no momento";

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
 * Responsáveis numa linha, como na Revisão do cadastro (PROP 05.52): o
 * principal primeiro, com "(principal)", e os demais na ordem em que vieram,
 * separados por vírgula e "e" antes do último. Sem responsáveis, "".
 */
export function describeManagersLine(managers) {
  const names = sortManagersForDisplay(managers).map((manager) =>
    manager.primary ? `${formatManagerName(manager)} (principal)` : formatManagerName(manager),
  );

  if (names.length <= 1) return names[0] ?? "";
  return `${names.slice(0, -1).join(", ")} e ${names[names.length - 1]}`;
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
 * Bloqueio da inativação (`PROPERTY_HAS_LINKED_USERS`, PROP 05.23): o texto com
 * os colaboradores de `details.linkedUsersCount` e a caixa com a quantidade a
 * transferir ou inativar e, separados, os convites pendentes de
 * `details.effects.pendingInvitationsCount`, como no contrato (SPEC-005, D9).
 * Sem `details.effects`, como antes da SPEC-010, só os colaboradores. Devolve
 * `{ description, impacts }`.
 */
export function describeInactivationBlock(name, details = {}) {
  const users = details.linkedUsersCount ?? 0;
  const invitations = details.effects?.pendingInvitationsCount ?? 0;
  const description =
    users === 1
      ? `${name} ainda tem 1 colaborador ativo. Transfira ou inative essa pessoa antes.`
      : `${name} ainda tem ${users} colaboradores ativos. Transfira ou inative essas pessoas antes.`;
  const impacts = [
    users === 1
      ? "1 colaborador para transferir ou inativar"
      : `${users} colaboradores para transferir ou inativar`,
  ];

  // Os convites não bloqueiam: são os que a inativação cancelaria, e o item só
  // aparece com algum (DOC-066).
  if (invitations > 0) {
    impacts.push(
      invitations === 1
        ? "Além disso, 1 convite pendente será cancelado na inativação"
        : `Além disso, ${invitations} convites pendentes serão cancelados na inativação`,
    );
  }

  return { description, impacts };
}

// Valor vazio em "Ver alterações" (PROP 05.40), que o frame não desenha.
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
  ["managers", "Responsáveis"],
  ["phone", "Telefone de contato", formatPhone],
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

function describeChange(field, label, before, after, format, states) {
  if (field === "photoFileId") return { field, label, summary: "Foto alterada" };

  // A lista de responsáveis (SPEC-013), no texto da Revisão (PROP 05.52); sem
  // o nome de alguém, só que mudou.
  if (field === "managers") {
    const hasAllNames = [before, after].every((version) =>
      (version.managers ?? []).every((manager) => manager.name),
    );
    if (!hasAllNames) return { field, label, summary: "Responsáveis alterados" };
    const line = (version) => describeManagersLine(version.managers) || EMPTY_CHANGE_VALUE;
    return { field, label, before: line(before), after: line(after) };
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
 * before, after }`, ou `{ field, label, summary }` para a foto e para os
 * responsáveis sem nome (SPEC-005, D10; seção 2 das regras do aplicativo;
 * SPEC-013).
 * Campo ausente e campo vazio contam como iguais. `states` são as opções do
 * formulário, para o rótulo do estado.
 */
export function describePropertyChanges(before, after, { states } = {}) {
  if (!before || !after) return [];

  return CHANGE_FIELDS.filter(
    ([field]) => comparableValue(before, field) !== comparableValue(after, field),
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
