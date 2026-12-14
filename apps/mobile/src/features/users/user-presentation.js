// Como os dados de Usuários aparecem na tela. Os textos são os da
// Especificação de UX/UI — Usuários (TASK-UX-012); nada aqui decide regra de
// negócio.

import {
  USER_STATUS,
  USER_STATUS_LABELS,
} from "@/services/users/users-service";
import { colors } from "@/theme";

const STATUS_COLORS = Object.freeze({
  success: { background: colors.status.successBackground, color: colors.status.successText },
  warning: { background: colors.status.warningBackground, color: colors.status.warningText },
  neutral: { background: colors.status.neutralBackground, color: colors.status.neutralText },
  danger: { background: colors.status.dangerBackground, color: colors.status.dangerText },
});

const STATUS_TONE = Object.freeze({
  [USER_STATUS.ACTIVE]: "success",
  [USER_STATUS.INVITED]: "warning",
  [USER_STATUS.REGISTRATION_PENDING]: "warning",
  [USER_STATUS.INVITATION_EXPIRED]: "danger",
  [USER_STATUS.INVITATION_CANCELLED]: "neutral",
  [USER_STATUS.INACTIVE]: "neutral",
  [USER_STATUS.BLOCKED]: "neutral",
});

/** Rótulo e cores do selo de situação de um usuário. */
export function getUserStatusPresentation(status) {
  const tone = STATUS_TONE[status] ?? "neutral";

  return { label: USER_STATUS_LABELS[status] ?? "Situação desconhecida", ...STATUS_COLORS[tone] };
}

// Na lista de convites o selo é mais curto, "Pendente" e "Expirado", e tem
// contorno (USR 08 revisado, TASK-USER-025).
const INVITATION_BADGES = Object.freeze({
  [USER_STATUS.INVITED]: {
    label: "Pendente",
    background: colors.status.pendingBadgeBackground,
    border: colors.status.pendingBadgeBorder,
    color: colors.status.pendingBadgeText,
  },
  [USER_STATUS.INVITATION_EXPIRED]: {
    label: "Expirado",
    background: colors.status.expiredBadgeBackground,
    border: colors.status.expiredBadgeBorder,
    color: colors.status.expiredBadgeText,
  },
});

export function getInvitationBadge(status) {
  return INVITATION_BADGES[status] ?? getUserStatusPresentation(status);
}

/**
 * Nome a exibir. Convidados e cadastros pendentes ainda não têm nome: a tela
 * mostra o e-mail no lugar (FR-025 da SPEC-015). Para quem não tem
 * `users.personalData.read`, o servidor manda só o e-mail mascarado (ADR-055).
 */
export function getDisplayName(user) {
  return user?.name || user?.email || user?.maskedEmail || "";
}

/**
 * Iniciais do avatar: primeira letra do nome e do sobrenome ou, sem nome, a
 * primeira do e-mail, que a máscara mantém visível.
 */
export function getInitials(user) {
  const words = user?.name
    ? user.name.split(/\s+/).filter(Boolean)
    : [String(user?.email ?? user?.maskedEmail ?? "").split("@")[0]];
  const initials = words
    .slice(0, 2)
    .map((word) => word[0])
    .join("")
    .toUpperCase();

  return initials || "?";
}

/** "Cargo · Setor" do vínculo oficial, ou vazio sem vínculo. */
export function describeJobAndSector(user, separator = " · ") {
  const link = user?.officialLink;
  if (!link) return "";

  return [link.jobTitle?.name, link.sector?.name].filter(Boolean).join(separator);
}

const pad = (value) => String(value).padStart(2, "0");

/** `AAAA-MM-DD` (ou ISO com hora) → `dd/mm/aaaa`. */
export function formatDate(value) {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(value ?? ""));

  return match ? `${match[3]}/${match[2]}/${match[1]}` : "";
}

/** ISO com hora → `dd/mm/aaaa às HH:MM`, no fuso do aparelho. */
export function formatDateTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";

  return `${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()} às ${pad(
    date.getHours(),
  )}:${pad(date.getMinutes())}`;
}

/** `52998224725` → `529.982.247-25`. */
export function formatCpf(cpf) {
  const digits = String(cpf ?? "").replace(/\D/g, "");
  if (digits.length !== 11) return cpf ?? "";

  return digits.replace(/(\d{3})(\d{3})(\d{3})(\d{2})/, "$1.$2.$3-$4");
}

/** `+5541999998888` → `(41) 99999-8888`. */
export function formatPhone(phone) {
  const digits = String(phone ?? "").replace(/\D/g, "").replace(/^55(?=\d{10,11}$)/, "");

  if (digits.length === 11) return digits.replace(/(\d{2})(\d{5})(\d{4})/, "($1) $2-$3");
  if (digits.length === 10) return digits.replace(/(\d{2})(\d{4})(\d{4})/, "($1) $2-$3");

  return phone ?? "";
}

/** "Rua XV de Novembro, 1200 — Curitiba/PR" (USR 04). */
export function formatAddress(address) {
  if (!address) return "";

  const street = [address.street, address.number].filter(Boolean).join(", ");
  const location = [address.city, address.state].filter(Boolean).join("/");

  return [street, location].filter(Boolean).join(" — ");
}

/** Opções do filtro de situação, em chips (USR 01.7). */
export const STATUS_FILTER_OPTIONS = Object.freeze([
  { key: "all", label: "Todos", statuses: [] },
  { key: "active", label: "Ativo", statuses: [USER_STATUS.ACTIVE] },
  { key: "inactive", label: "Inativo", statuses: [USER_STATUS.INACTIVE] },
  {
    key: "pending-invitation",
    label: "Convite pendente",
    statuses: [USER_STATUS.INVITED, USER_STATUS.INVITATION_EXPIRED],
  },
  {
    key: "registration-pending",
    label: "Cadastro pendente",
    statuses: [USER_STATUS.REGISTRATION_PENDING],
  },
]);

/** "3 convites • 2 pendentes • 1 expirado" (USR 08). */
export function describeInvitationSummary({ total, invited, expired }) {
  const plural = (count, singular, pluralForm) => `${count} ${count === 1 ? singular : pluralForm}`;

  // Situação sem convites fica de fora: "2 convites • 2 pendentes" (USR 08.7).
  return [
    plural(total, "convite", "convites"),
    invited > 0 && plural(invited, "pendente", "pendentes"),
    expired > 0 && plural(expired, "expirado", "expirados"),
  ]
    .filter(Boolean)
    .join(" • ");
}

/**
 * "<Propriedade> • Enviado em <data> às <hora> • expira em <data> às <hora>";
 * no convite expirado, "expirou em".
 */
export function describeInvitationTimes(user) {
  const invitation = user?.invitation;
  if (!invitation) return "";

  const expiry =
    user.status === USER_STATUS.INVITATION_EXPIRED ? "expirou em" : "expira em";

  return [
    user.officialLink?.property?.name,
    `Enviado em ${formatDateTime(invitation.sentAt)}`,
    `${expiry} ${formatDateTime(invitation.expiresAt)}`,
  ]
    .filter(Boolean)
    .join(" • ");
}
