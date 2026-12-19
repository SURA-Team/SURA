import { createElement } from "react";
import { BUTTON_STYLES } from "@/components/ui/Button";
import LinkBlockedItems from "@/features/links/components/LinkBlockedItems";
import { BLOCKED_INVITATIONS_NOTE } from "@/features/links/link-blocked-removal";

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
    iconName: "confirmed",
    title: "Alterações salvas",
    description,
    primaryAction: { label: "Fechar" },
  };
}

/** Descartar alterações (VINC 08.18 e 08.39), com "Sim, descartar". */
export function discardChangesDialog(onDiscard) {
  return {
    iconName: "alert",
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
    iconName: "alert",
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
    iconName: "alert",
    title: "Trocar os perfis do cargo?",
    description: `O cargo tem ${count} perfis. Ao salvar, os demais deixam de valer para os próximos convites e transferências, e ele fica só com o perfil escolhido.`,
    primaryAction: { label: "Trocar perfis", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/**
 * Aviso de alcance antes de gravar os setores do tipo, com a quantidade de
 * propriedades (VINC 11.02) ou, sem o número, sem ela (VINC 11.04; SPEC-011,
 * DEC-067 q2). Não se fecha sozinho: `onSave` decide
 * entre fechar e trocar pelo pop-up da recusa. "Voltar" fecha sem gravar e
 * mantém a seleção.
 */
export function typeSectorsReachDialog(typeLabel, onSave, propertiesCount) {
  // Com 0 ou sem o número, o texto sem quantidade.
  const reach = !propertiesCount
    ? "em todas as propriedades"
    : propertiesCount === 1
      ? "na única propriedade"
      : `nas ${propertiesCount} propriedades`;

  return {
    iconName: "alert",
    title: "A mudança vale para todas as propriedades deste tipo",
    description: `Os setores marcados passam a valer ${reach} do tipo ${typeLabel}.`,
    primaryAction: { label: "Salvar alterações", onPress: onSave, closeOnPress: false },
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
    iconName: "alert",
    title: "O setor vai ficar sem cargos",
    description: "Tudo bem, isso é permitido.",
    primaryAction: { label: "Salvar mesmo assim", onPress: onSave, closeOnPress: false },
    secondaryAction: { label: "Voltar" },
  };
}

/** `SECTOR_ALREADY_INACTIVE` na gravação dos cargos do setor (VINC 08.42). */
export function inactiveSectorDialog() {
  return {
    iconName: "alert",
    title: "Este setor está inativo",
    description:
      "Não é possível mudar os cargos de um setor inativo. Reative o setor para editar. Nada foi alterado.",
    primaryAction: { label: "Entendi" },
  };
}

/**
 * Retirada bloqueada por pessoas ativas (VINC 08.20 e 08.41): o texto de
 * `link-blocked-removal.js`, as linhas do que impediu a retirada, a nota dos
 * convites e só "Entendi" (esclarecimento de 2026-12-09; DEC-033 q5).
 *
 * @param {"building" | "briefcase"} icon das linhas: propriedade ou cargo.
 */
export function blockedRemovalDialog({ title, description, items, more }, icon) {
  return {
    iconName: "error",
    title,
    description,
    children: createElement(LinkBlockedItems, {
      icon,
      items,
      more,
      note: BLOCKED_INVITATIONS_NOTE,
    }),
    primaryAction: { label: "Entendi" },
  };
}
