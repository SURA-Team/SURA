// Formulário de cargo: valores, validação e tradução das recusas do servidor
// (TASK-ORG-013; CARG 02.1 a 02.8 e 04 a 04.3; seção 7.2 da especificação de
// UX/UI).
//
// O cargo do catálogo não tem setor (RN-ORG-201). O cadastro pede ao menos um
// perfil, sem o `admin`, gravado na segunda etapa (`replaceJobTitleRoles`,
// ADR-030). A edição não oferece perfis nem cargo superior, que ficam no menu
// Vínculos (TASK-ORG-018); ela reenvia o cargo superior como está.

import { ApiRequestError } from "@/services/http/errors";

export const JOB_TITLE_FIELD_MESSAGES = Object.freeze({
  required: "Campo obrigatório.",
  nameTaken: "Já existe um cargo com este nome no SURA.",
  // Sem texto no Conteúdo e Mensagens: provisório, no padrão de "Selecione ao
  // menos um setor para o tipo." (seção 4.5).
  rolesRequired: "Selecione ao menos um perfil.",
});

export const INITIAL_JOB_TITLE_FORM_VALUES = Object.freeze({
  name: "",
  description: "",
  roles: Object.freeze([]),
});

export function toJobTitleFormValues(jobTitle) {
  return { name: jobTitle.name ?? "", description: jobTitle.description ?? "" };
}

/** Nome obrigatório; descrição opcional (RN-ORG-108). Vale para a edição. */
export function validateJobTitleForm(values) {
  return values.name.trim() ? {} : { name: JOB_TITLE_FIELD_MESSAGES.required };
}

/** Cadastro: também ao menos um perfil (RN-ORG-107 e ADR-030). */
export function validateNewJobTitleForm(values) {
  const errors = validateJobTitleForm(values);

  if (!values.roles?.length) errors.roles = JOB_TITLE_FIELD_MESSAGES.rolesRequired;

  return errors;
}

/** Perfis oferecidos no cadastro: todos, menos os protegidos, como o `admin`. */
export function toRoleOptions(roles = []) {
  return roles
    .filter((role) => !role.protected)
    .map((role) => ({ label: role.name, value: role.code, description: role.description }));
}

/**
 * `JobTitleInput`, sem os perfis, que vão em `replaceJobTitleRoles`. Na edição,
 * `parentJobTitleId` vai como está: ausente, ele levaria o cargo ao topo da
 * árvore (ADR-030).
 */
export function toJobTitleInput(values, { parentJobTitleId } = {}) {
  const description = values.description.trim();

  return {
    name: values.name.trim(),
    ...(description ? { description } : {}),
    ...(parentJobTitleId !== undefined ? { parentJobTitleId } : {}),
  };
}

export function hasJobTitleChanges(values, savedValues) {
  return (
    values.name.trim() !== savedValues.name.trim() ||
    values.description.trim() !== savedValues.description.trim()
  );
}

/**
 * Traduz a recusa do servidor para o formulário:
 *
 * - `JOB_TITLE_ALREADY_EXISTS` aponta o nome (CARG 02.7);
 * - `VALIDATION_ERROR` com `details.field` igual a `name` aponta o campo;
 * - o resto vira uma mensagem geral.
 *
 * Devolve `{ field, fieldMessage, message }`.
 */
export function readJobTitleSubmitError(error) {
  if (!(error instanceof ApiRequestError)) {
    return { message: "Não foi possível salvar. Tente novamente." };
  }

  if (error.code === "JOB_TITLE_ALREADY_EXISTS") {
    return { field: "name", fieldMessage: JOB_TITLE_FIELD_MESSAGES.nameTaken };
  }

  if (error.code === "VALIDATION_ERROR") {
    if (error.details?.field === "name") {
      return { field: "name", fieldMessage: JOB_TITLE_FIELD_MESSAGES.required };
    }

    return { message: "Confira os campos preenchidos e tente de novo." };
  }

  if (error.status === 0) {
    return { message: "Não foi possível conectar. Verifique sua internet e tente novamente." };
  }

  return { message: "Não foi possível salvar. Tente novamente." };
}

/** Linhas da etapa "Revisão" (CARG 02.2), com os nomes dos perfis escolhidos. */
export function describeJobTitleReview(values, roleOptions = []) {
  const roleNames = roleOptions
    .filter((option) => values.roles?.includes(option.value))
    .map((option) => option.label);

  return [
    ["Nome do cargo", values.name.trim()],
    ["Perfis do cargo", roleNames.join(", ")],
    ["Situação", "Ativo"],
    ["Descrição do cargo", values.description.trim()],
  ];
}
