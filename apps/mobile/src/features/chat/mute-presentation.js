import { MUTE_DURATION } from "@/services/chat/chat-types";
import { describeConversation } from "./conversation-presentation";

// Textos do silêncio da conversa (SPEC-028, T021; CHAT 28.05 a 28.07). Os
// frames desenham o silêncio de 8 horas que vence no mesmo dia; "amanhã", a
// data, "1 semana" e "Sempre" seguem o mesmo padrão e estão no relatório da
// conferência como pedido à UX/UI.

/** Opções da folha, na ordem do CHAT 28.05. */
export const MUTE_OPTIONS = Object.freeze([
  { value: MUTE_DURATION.EIGHT_HOURS, icon: "clock-regular", label: "Por 8 horas" },
  { value: MUTE_DURATION.ONE_WEEK, icon: "calendar", label: "Por 1 semana" },
  {
    value: MUTE_DURATION.ALWAYS,
    icon: "bell-off",
    label: "Sempre",
    description: "Até você ativar os avisos de novo",
  },
]);

// O frame abre com "Por 8 horas" marcado.
export const DEFAULT_MUTE_DURATION = MUTE_DURATION.EIGHT_HOURS;

const MENTION_NOTE = "Você ainda é avisado quando alguém mencionar você.";

const DURATION_LABEL = Object.freeze({
  [MUTE_DURATION.EIGHT_HOURS]: "8 horas",
  [MUTE_DURATION.ONE_WEEK]: "1 semana",
});

function startOfDay(value) {
  return new Date(value.getFullYear(), value.getMonth(), value.getDate()).getTime();
}

function timeOf(date) {
  return new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", minute: "2-digit" }).format(date);
}

function daysUntil(date, now) {
  return Math.round((startOfDay(date) - startOfDay(now)) / 86400000);
}

/** "hoje, 18:31", "amanhã, 02:05" ou "25/12, 10:31". */
export function formatMuteUntil(until, now = new Date()) {
  const date = new Date(until);
  if (Number.isNaN(date.getTime())) return "";

  const days = daysUntil(date, now);
  if (days <= 0) return `hoje, ${timeOf(date)}`;
  if (days === 1) return `amanhã, ${timeOf(date)}`;

  const day = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit" }).format(date);

  return `${day}, ${timeOf(date)}`;
}

/** "Silenciada até hoje, 18:31" ou, sem prazo, "Silenciada". */
function mutedUntilOf(mute, now) {
  return mute.until ? `Silenciada até ${formatMuteUntil(mute.until, now)}` : "Silenciada";
}

/**
 * Subtítulo do cabeçalho da conversa silenciada (CHAT 28.06 e 28.07): "Grupo ·
 * Silenciada até hoje, 18:31". Na conversa 1 pra 1, sem o tipo. Sem silêncio,
 * `null`.
 */
export function muteSubtitleOf(conversation, mute, now = new Date()) {
  if (!mute) return null;

  const { badge } = describeConversation(conversation);

  return [badge, mutedUntilOf(mute, now)].filter(Boolean).join(" · ");
}

/**
 * Aviso de quem tira o silêncio ("Ativar avisos"), no mesmo estilo do sucesso
 * do CHAT 28.06. Não desenhado no frame; texto aprovado pela UX/UI em
 * 2026-12-19 (PR #165).
 */
export const UNMUTE_SUCCESS = "Avisos ativados.";

/** Texto da faixa do CHAT 28.07. */
export function mutedBannerTextOf(mute, now = new Date()) {
  return `${mutedUntilOf(mute, now)}. ${MENTION_NOTE}`;
}

/**
 * Aviso de sucesso do CHAT 28.06: "Conversa silenciada por 8 horas, até
 * 18:31." No mesmo dia, só a hora, como no frame.
 */
export function muteSuccessOf(mute, now = new Date()) {
  const label = DURATION_LABEL[mute?.duration];
  if (!label || !mute.until) return "Conversa silenciada.";

  const date = new Date(mute.until);
  const until = daysUntil(date, now) <= 0 ? timeOf(date) : formatMuteUntil(mute.until, now);

  return `Conversa silenciada por ${label}, até ${until}.`;
}
