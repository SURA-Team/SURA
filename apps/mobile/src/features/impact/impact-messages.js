// Textos e pop-ups comuns às cinco ações da SPEC-010 (inativar propriedade,
// setor e cargo; retirar setor do tipo e cargo do setor), nos frames PROP, SET,
// CARG e VINC 10.x e nas Mensagens de Estrutura Organizacional e de Vínculos.
// Nenhum texto diz que quem enviou o convite será avisado: o aviso é da
// SPEC-040 (DEC-060). Os singulares não estão nos frames e seguem o plural
// deles, conforme as Mensagens.

import { BUTTON_STYLES } from "@/components/ui/Button";
import { colors } from "@/theme";

export const IMPACT_ICONS = Object.freeze({
  INVITATIONS: "user-plus-phosphor",
  HISTORY: "clock-outline",
  USERS: "users-phosphor",
  JOB_TITLES: "list-bullets-phosphor",
  LEAVING: "x-circle-phosphor",
});

/** Âmbar dos convites que serão cancelados, nas confirmações (PROP, SET, CARG 10.01; VINC 10.01 e 10.04). */
const WILL_CANCEL_ICON_COLOR = colors.wireframe.warningNoticeText;

/**
 * Aparência dos pop-ups dos frames 10.x: ícone de 32 num círculo de 64, âmbar na
 * confirmação e no aviso e vermelho no bloqueio, e título em Inter (`frame`).
 */
export const IMPACT_ICON_STYLES = Object.freeze({
  WARNING: Object.freeze({
    variant: "frame",
    iconSize: 32,
    iconName: "warning-phosphor",
    iconColor: colors.frames.warningIcon,
    iconBackgroundColor: colors.frames.warningSurface,
  }),
  BLOCKED: Object.freeze({
    variant: "frame",
    iconSize: 32,
    iconName: "x-circle-phosphor",
    iconColor: colors.frames.error,
    iconBackgroundColor: colors.frames.errorSurface,
  }),
});

/** Inteiro não negativo; qualquer outra coisa conta como zero. */
export function toCount(value) {
  return Number.isInteger(value) && value > 0 ? value : 0;
}

/** "{m} convites pendentes serão cancelados." (PROP, SET, CARG 10.01 e VINC 10.01 e 10.04). */
export function willCancelInvitationsText(count) {
  return count === 1
    ? "1 convite pendente será cancelado."
    : `${count} convites pendentes serão cancelados.`;
}

/** Linha de convites dentro do bloqueio, que os informa sem impedir (PROP 10.03). */
export function wouldCancelInvitationsText(count) {
  return count === 1
    ? "1 convite pendente seria cancelado. Ele não impede."
    : `${count} convites pendentes seriam cancelados. Eles não impedem.`;
}

/** "{n} pessoas ativas", do bloco "O que impede" (PROP 10.03 e CARG 10.03). */
export function activePeopleText(count) {
  return count === 1 ? "1 pessoa ativa" : `${count} pessoas ativas`;
}

/**
 * Aviso de sucesso com convites cancelados (PROP, SET, CARG 10.04 e VINC
 * 10.07): "{Propriedade inativada}. {m} convites pendentes foram cancelados."
 * Sem convites cancelados, devolve `null` e vale o aviso das specs das telas.
 */
export function cancelledInvitationsNotice(prefix, count) {
  const cancelled = toCount(count);

  if (cancelled === 0) return null;

  return cancelled === 1
    ? `${prefix} 1 convite pendente foi cancelado.`
    : `${prefix} ${cancelled} convites pendentes foram cancelados.`;
}

/** Linha dos convites da caixa de efeitos da confirmação; sem convites, nenhuma. */
export function invitationsEffectRows(count) {
  const pending = toCount(count);

  return pending > 0
    ? [
        {
          icon: IMPACT_ICONS.INVITATIONS,
          iconColor: WILL_CANCEL_ICON_COLOR,
          text: willCancelInvitationsText(pending),
        },
      ]
    : [];
}

/**
 * Serviço de Usuários indisponível na ação ou falha da consulta prévia
 * (PROP, SET 10.05; CARG 10.05; VINC 10.08; DEC-083 q1). `onRetry` repete a ação
 * ou a consulta e decide o pop-up seguinte; "Fechar" só fecha.
 */
export function impactUnavailableDialog(onRetry, { hint, title = "Não foi possível inativar agora" } = {}) {
  const message = "O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado.";

  return {
    ...IMPACT_ICON_STYLES.WARNING,
    title,
    description: hint ? `${message} ${hint}` : message,
    primaryAction: {
      label: "Tentar novamente",
      loadingLabel: "Tentando…",
      onPress: onRetry,
      closeOnPress: false,
    },
    secondaryAction: { label: "Fechar" },
  };
}

/** Botão destrutivo das confirmações, com "Inativando…" durante o envio. */
export function destructiveAction(label, onPress, loadingLabel = "Inativando…") {
  return {
    label,
    loadingLabel,
    buttonStyle: BUTTON_STYLES.DANGER,
    onPress,
    closeOnPress: false,
  };
}
