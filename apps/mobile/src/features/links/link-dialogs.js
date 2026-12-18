import { BUTTON_STYLES } from "@/components/ui/Button";
import {
  IMPACT_ICON_STYLES,
  activePeopleText,
  destructiveAction,
  impactUnavailableDialog,
  invitationsEffectRows,
  toCount,
} from "@/features/impact/impact-messages";

// Pop-ups do menu Vínculos, com os textos do Conteúdo e Mensagens — Vínculos
// (seções 3 e 5.1). Cada função devolve as props do `AppModal`.

/**
 * Alterações salvas (VINC 09.1 a 09.4). Em Cargos, `description` diz qual das
 * duas gravações foi salva (seção 3.2).
 */
export function savedDialog(description = "As alterações foram salvas e registradas.") {
  return {
    iconName: "confirmed",
    title: "Alterações salvas",
    description,
    primaryAction: { label: "Fechar" },
  };
}

/** Descartar alterações (VINC 10.1 a 10.4). */
export function discardChangesDialog(onDiscard) {
  return {
    iconName: "alert",
    title: "Descartar alterações?",
    description: "Você tem alterações não salvas. Se sair agora, elas serão perdidas.",
    primaryAction: {
      label: "Descartar",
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

function joinNames(names) {
  if (names.length <= 1) return names[0] ?? "";

  return `${names.slice(0, -1).join(", ")} e ${names[names.length - 1]}`;
}

function peopleText(count) {
  return count === 1 ? "1 pessoa" : `${count} pessoas`;
}

/**
 * Aviso de alcance ao salvar os setores do tipo (VINC 10.01 e 10.02): o que
 * sai do tipo e os convites a cancelar, quando houver. Não se fecha sozinho:
 * `onApply` decide o pop-up seguinte.
 */
export function typeSectorsScopeDialog(
  typeLabel,
  { removedSectorNames = [], pendingInvitationsCount = 0 } = {},
  onApply,
) {
  const leaving = removedSectorNames.map((name) => ({
    icon: "x-circle",
    text: `${name} sai do tipo ${typeLabel}.`,
  }));

  return {
    ...IMPACT_ICON_STYLES.WARNING,
    title: "A mudança vale para todas as propriedades deste tipo",
    description: `Os setores marcados passam a valer em todas as propriedades do tipo ${typeLabel}.`,
    sections: [{ rows: [...leaving, ...invitationsEffectRows(pendingInvitationsCount)] }],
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
 * Retirada de setor do tipo bloqueada (VINC 10.03): uma linha por propriedade
 * com pessoas ativas, somando os setores retirados. Só **Entendi** (DEC-033 q5).
 */
export function typeSectorsBlockedDialog(details = {}) {
  const sectors = Array.isArray(details.sectors) ? details.sectors : [];
  const names = sectors.map((sector) => sector.name).filter(Boolean);
  const properties = new Map();

  sectors.forEach((sector) =>
    (sector.properties ?? []).forEach((property) => {
      const known = properties.get(property.id) ?? { name: property.name, count: 0 };
      known.count += toCount(property.linkedUsersCount);
      properties.set(property.id, known);
    }),
  );

  return {
    ...IMPACT_ICON_STYLES.BLOCKED,
    title: "Não é possível retirar o setor",
    description: `${joinNames(names) || "O setor"} ${names.length > 1 ? "têm" : "tem"} pessoas ativas nestas propriedades. Transfira as pessoas antes de retirar. Nada foi alterado.`,
    records: [...properties.values()].map((property) => ({
      icon: "building",
      name: property.name,
      subtitle: peopleText(property.count),
    })),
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
    sections: [{ rows: invitationsEffectRows(pendingInvitationsCount) }],
    primaryAction: destructiveAction("Sim, retirar e salvar", onConfirm, "Salvando…"),
    secondaryAction: { label: "Voltar" },
  };
}

/**
 * Retirada de cargo do setor bloqueada (VINC 10.06): uma linha por cargo com
 * pessoas ativas no setor. Só **Entendi** (DEC-033 q5).
 */
export function sectorJobTitlesBlockedDialog(sectorName, details = {}) {
  const jobTitles = Array.isArray(details.jobTitles) ? details.jobTitles : [];

  return {
    ...IMPACT_ICON_STYLES.BLOCKED,
    title: "Não é possível retirar o cargo",
    description: `Estes cargos têm pessoas ativas no setor ${sectorName}. Transfira as pessoas antes de retirar. Nada foi alterado.`,
    records: jobTitles.map((jobTitle) => ({
      icon: "user",
      name: jobTitle.name,
      subtitle: activePeopleText(toCount(jobTitle.linkedUsersCount)),
    })),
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
