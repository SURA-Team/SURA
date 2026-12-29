import { BUTTON_STYLES } from "@/components/ui/Button";
import {
  IMPACT_ICONS,
  IMPACT_ICON_STYLES,
  destructiveAction,
  impactUnavailableDialog,
  invitationsEffectRows,
} from "@/features/impact/impact-messages";
import { joinNames } from "@/features/links/link-blocked-removal";

// Pop-ups do menu Vínculos, com os textos dos frames VINC 08.xx (D16 da
// pesquisa da SPEC-008) e, no que eles não desenham, os do Conteúdo e Mensagens
// — Vínculos (seções 3 e 5.1). Cada função devolve as props do `AppModal`.

/**
 * Alterações salvas, no bloco de perfis do cargo. As seleções e o cargo
 * superior mostram "Alterações salvas." no aviso da tela (VINC 08.10, 08.32 e
 * 08.54). `description` diz qual gravação foi salva (seção 3.2).
 */
export function savedDialog(description = "As alterações foram salvas e registradas.") {
  return {
    iconName: "check-circle",
    title: "Alterações salvas",
    description,
    primaryAction: { label: "Fechar" },
  };
}

/** Descartar alterações (VINC 08.18 e 08.39), com "Sim, descartar". */
export function discardChangesDialog(onDiscard) {
  return {
    iconName: "alert-triangle",
    title: "Descartar alterações?",
    description: "Você tem alterações não salvas. Se sair agora, elas serão perdidas.",
    primaryAction: {
      label: "Sim, descartar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onDiscard,
    },
    secondaryAction: { label: "Continuar editando" },
  };
}

/**
 * Falta de permissão na gravação (seção 3.1), sem o nome técnico da permissão
 * (ADR-019). `subject`: "os setores do tipo", "os cargos do setor"…
 */
export function forbiddenDialog(subject) {
  return {
    iconName: "alert-triangle",
    title: "Sem permissão para esta ação",
    description: `Seu perfil não permite alterar ${subject}. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

/**
 * Confirma a troca dos perfis de um cargo que tem mais de um pelo perfil
 * escolhido. Texto provisório, sem frame nem Mensagens. Não se fecha sozinho:
 * `onConfirm` fecha e grava.
 */
export function replaceMultipleRolesDialog(count, onConfirm) {
  return {
    iconName: "alert-triangle",
    title: "Trocar os perfis do cargo?",
    description: `O cargo tem ${count} perfis. Ao salvar, os demais deixam de valer para os próximos convites e transferências, e ele fica só com o perfil escolhido.`,
    primaryAction: { label: "Trocar perfis", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/** Caixa de efeitos do pop-up; sem linhas, nenhuma: ele não guarda o espaço dela (VINC 11.02). */
function effectSections(rows) {
  return rows.length > 0 ? [{ rows }] : undefined;
}

/**
 * Aviso de alcance ao salvar os setores do tipo: o que sai do tipo e os
 * convites a cancelar, quando houver (VINC 10.01 e 10.02), e a quantidade de
 * propriedades (VINC 11.02) ou, sem o número, sem ela (VINC 11.04; SPEC-011,
 * DEC-067 q2). Não se fecha sozinho: `onApply` decide o pop-up seguinte.
 */
export function typeSectorsScopeDialog(
  typeLabel,
  { removedSectorNames = [], pendingInvitationsCount = 0, propertiesCount } = {},
  onApply,
) {
  // Com 0 ou sem o número, o texto sem quantidade.
  const reach = !propertiesCount
    ? "em todas as propriedades"
    : propertiesCount === 1
      ? "na única propriedade"
      : `nas ${propertiesCount} propriedades`;
  const leaving = removedSectorNames.map((name) => ({
    icon: IMPACT_ICONS.LEAVING,
    text: `${name} sai do tipo ${typeLabel}.`,
  }));

  return {
    ...IMPACT_ICON_STYLES.WARNING,
    title: "A mudança vale para todas as propriedades deste tipo",
    description: `Os setores marcados passam a valer ${reach} do tipo ${typeLabel}.`,
    sections: effectSections([...leaving, ...invitationsEffectRows(pendingInvitationsCount)]),
    primaryAction: {
      label: "Salvar alterações",
      loadingLabel: "Salvando…",
      onPress: onApply,
      closeOnPress: false,
    },
    secondaryAction: { label: "Voltar" },
  };
}

/**
 * Salvar os cargos do setor sem nenhum cargo marcado (VINC 08.31; FR-022 e
 * DEC-064 q2): nada é gravado antes de "Salvar mesmo assim". Não se fecha
 * sozinho, como o aviso de alcance.
 */
export function emptySectorJobTitlesDialog(onSave) {
  return {
    iconName: "alert-triangle",
    title: "O setor vai ficar sem cargos",
    description: "Tudo bem, isso é permitido.",
    primaryAction: { label: "Salvar mesmo assim", onPress: onSave, closeOnPress: false },
    secondaryAction: { label: "Voltar" },
  };
}

/** `SECTOR_ALREADY_INACTIVE` na gravação dos cargos do setor (VINC 08.42). */
export function inactiveSectorDialog() {
  return {
    iconName: "alert-triangle",
    title: "Este setor está inativo",
    description:
      "Não é possível mudar os cargos de um setor inativo. Reative o setor para editar. Nada foi alterado.",
    primaryAction: { label: "Entendi" },
  };
}

/**
 * Confirmação da retirada de cargos do setor (VINC 10.04 e 10.05), com a linha
 * dos convites a cancelar, quando houver. Não se fecha sozinha.
 */
export function sectorJobTitlesRemovalDialog(
  sectorName,
  removedJobTitleNames,
  { pendingInvitationsCount = 0 } = {},
  onConfirm,
) {
  const plural = removedJobTitleNames.length > 1;

  return {
    ...IMPACT_ICON_STYLES.WARNING,
    title: "Retirar cargos do setor?",
    description: plural
      ? `${joinNames(removedJobTitleNames)} saem do setor ${sectorName}. Os cargos continuam ativos nos outros setores.`
      : `${removedJobTitleNames[0]} sai do setor ${sectorName}. O cargo continua ativo nos outros setores.`,
    sections: effectSections(invitationsEffectRows(pendingInvitationsCount)),
    primaryAction: destructiveAction("Sim, retirar e salvar", onConfirm, "Salvando…"),
    secondaryAction: { label: "Voltar" },
  };
}

/**
 * Retirada bloqueada por pessoas ativas (VINC 10.03 e 10.06, no lugar do 08.20 e
 * do 08.41): o texto e as linhas de `link-blocked-removal.js` e só "Entendi"
 * (DEC-033 q5). Os convites não são citados: não impedem (SPEC-010, FR-020).
 *
 * @param {"building" | "user"} icon das linhas: propriedade ou cargo.
 */
export function blockedRemovalDialog({ title, description, items, more }, icon) {
  return {
    ...IMPACT_ICON_STYLES.BLOCKED,
    title,
    description,
    records: items.map((item) => ({ icon, name: item.title, subtitle: item.detail })),
    more,
    primaryAction: { label: "Entendi" },
  };
}

/**
 * Serviço de Usuários indisponível ou falha da consulta prévia ao salvar
 * (VINC 10.08; DEC-083 q1). **Tentar novamente** repete o que falhou.
 */
export function linkSaveUnavailableDialog(onRetry) {
  return impactUnavailableDialog(onRetry, { title: "Não foi possível salvar agora" });
}
