// Pop-ups de Cargos com o texto dos frames e do Conteúdo e Mensagens de
// Estrutura Organizacional (seções 3 e 6). Cada um é o objeto de props do
// `AppModal`, sem `visible` nem `onRequestClose`, que ficam com a tela. O cargo
// não tem controle otimista, então não há pop-up de conflito (TASK-DOC-042).

import { BUTTON_STYLES } from "@/components/ui/Button";

/**
 * Mensagens das confirmações de inativação (seção 6.2 das Mensagens) e de
 * reativação (seção 6.4). O bloco de ações do detalhe as usa como explicação
 * do efeito, para o mesmo efeito ter um só texto (DEC-031 q2 e DEC-029 q2).
 */
export const JOB_TITLE_INACTIVATION_MESSAGE =
  "Este cargo deixa de aparecer nas listas e não pode ser atribuído a novos colaboradores. O histórico é mantido.";
export const JOB_TITLE_ACTIVATION_MESSAGE =
  "Este cargo volta a ficar ativo e pode ser atribuído a novos colaboradores. Os colaboradores que o ocupavam não voltam a ele.";

/** CARG 07, 07.1 e 07.2: o servidor recusou com `FORBIDDEN`. */
export function jobTitleForbiddenDialog(action) {
  return {
    iconName: "alert",
    title: "Sem permissão para esta ação",
    description: `Seu perfil não permite ${action} cargos. Fale com o administrador do SURA.`,
    primaryAction: { label: "Entendi" },
  };
}

/**
 * CARG 04.3 da página REVIEW TELAS (TASK-ORG-044): sair da edição com
 * alterações não salvas. O frame diz "Sim, descartar", e não o "Descartar" do
 * pop-up compartilhado de propriedades e setores.
 */
export function jobTitleDiscardChangesDialog(onDiscard) {
  return {
    iconName: "alert",
    title: "Descartar alterações?",
    description:
      "Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.",
    primaryAction: {
      label: "Sim, descartar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onDiscard,
    },
    secondaryAction: { label: "Continuar editando" },
  };
}

/**
 * CARG 03.1. Não se fecha sozinho: `onConfirm` decide o pop-up seguinte.
 *
 * Botões **Sim, inativar** e **Manter ativo**, do frame e da spec, conforme a
 * DEC-031 q1; a seção 6.2 das Mensagens passa a seguir o mesmo texto (D12).
 */
export function jobTitleInactivationConfirmDialog(onConfirm) {
  return {
    iconName: "alert",
    title: "Inativar cargo?",
    description: JOB_TITLE_INACTIVATION_MESSAGE,
    primaryAction: {
      label: "Sim, inativar",
      buttonStyle: BUTTON_STYLES.DANGER,
      onPress: onConfirm,
      closeOnPress: false,
    },
    secondaryAction: { label: "Manter ativo" },
  };
}

/**
 * CARG 03.2, com a mensagem e os complementos de
 * `describeJobTitleInactivationBlock`. **Ver colaboradores** abre a lista de
 * usuários filtrada pelo cargo (SPEC-007, D12).
 */
export function jobTitleInactivationBlockedDialog(description, { onShowUsers } = {}) {
  return {
    iconName: "alert",
    title: "Não é possível inativar",
    description,
    primaryAction: { label: "Ver colaboradores", onPress: onShowUsers },
    secondaryAction: { label: "Entendi" },
  };
}

/**
 * 503 na inativação: o Serviço de Usuários não respondeu, e nada mudou (seção
 * 3.2 das Mensagens; SPEC-007, D12).
 */
export const JOB_TITLE_SAVE_FAILED_DIALOG = Object.freeze({
  iconName: "error",
  title: "Não foi possível inativar",
  description: "Não foi possível salvar. Tente novamente.",
  primaryAction: { label: "Entendi" },
});

/**
 * Falha de rede ou tempo esgotado ao salvar (SPEC-007, D8), com o texto da
 * DEC-031 q3 (mesma resposta da DEC-029 q5).
 */
export const JOB_TITLE_OFFLINE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Sem conexão",
  description: "Verifique a internet e tente novamente.",
  primaryAction: { label: "Entendi" },
});

/** `JOB_TITLE_ALREADY_INACTIVE`. Texto provisório, no padrão da propriedade. */
export const JOB_TITLE_ALREADY_INACTIVE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Cargo já inativo",
  description: "Este cargo já está inativo. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});

/**
 * CARG 07.18, com o texto proposto na seção 3.3 das Mensagens e o resumo dos
 * perfis e da situação do frame. "Cadastrar outro cargo" reabre o formulário
 * vazio (SPEC-007, D9). `summary` vai como conteúdo do `AppModal`.
 *
 * PENDENTE (T059): conferir o formato do resumo com o CARG 07.18.
 */
export function jobTitleCreatedDialog(
  name,
  roleNames,
  { onShowJobTitle, onBackToList, onCreateAnother },
) {
  return {
    iconName: "confirmed",
    title: "Cargo cadastrado",
    description: `${name} foi criado e já aparece na lista de cargos.`,
    summary: [
      { label: roleNames.length === 1 ? "PERFIL" : "PERFIS", value: roleNames.join(", ") },
      { label: "SITUAÇÃO", value: "Ativo" },
    ],
    primaryAction: { label: "Ver cargo", onPress: onShowJobTitle },
    secondaryAction: { label: "Voltar à lista", onPress: onBackToList },
    tertiaryAction: { label: "Cadastrar outro cargo", onPress: onCreateAnother },
  };
}

/**
 * Cargo criado, perfis não gravados (CARG 07.23; SPEC-007, D9; ADR-030): o cargo
 * fica sem perfil e não recebe convite até concluir em Vínculos → Cargos. O
 * texto é o da seção 6.3 das Mensagens de Vínculos, proposto e a validar pela
 * UX/UI (spec, "Pendências").
 */
export function jobTitleCreatedWithoutRolesDialog({ onCompleteInLinks, onShowJobTitle }) {
  return {
    iconName: "alert",
    title: "Cargo criado sem perfis",
    description:
      "O cargo foi cadastrado, mas os perfis não foram gravados. Conclua em Vínculos → Cargos.",
    primaryAction: { label: "Concluir em Vínculos → Cargos", onPress: onCompleteInLinks },
    secondaryAction: { label: "Ver cargo", onPress: onShowJobTitle },
  };
}

/**
 * Confirmação da reativação (seção 6.4 das Mensagens; TASK-ORG-024). Não se
 * fecha sozinha: `onConfirm` decide o pop-up seguinte.
 */
export function jobTitleActivationConfirmDialog(onConfirm) {
  return {
    iconName: "alert",
    title: "Reativar cargo?",
    description: JOB_TITLE_ACTIVATION_MESSAGE,
    primaryAction: { label: "Reativar", onPress: onConfirm, closeOnPress: false },
    secondaryAction: { label: "Cancelar" },
  };
}

/** `JOB_TITLE_ALREADY_ACTIVE` (seção 6.4 das Mensagens). */
export const JOB_TITLE_ALREADY_ACTIVE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Cargo já ativo",
  description: "Este cargo já está ativo. Atualizamos a tela com a situação atual.",
  primaryAction: { label: "Entendi" },
});
