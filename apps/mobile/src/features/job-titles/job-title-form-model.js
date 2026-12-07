// Formulário de cargo: valores, validação e tradução das recusas do servidor
// (TASK-ORG-013; CARG 02.1 a 02.8 e 04 a 04.3; seção 7.2 da especificação de
// UX/UI).
//
// O cargo do catálogo não tem setor (RN-ORG-201). O cadastro pede um perfil,
// sem o `admin`, gravado na segunda etapa (`replaceJobTitleRoles`, ADR-030),
// como lista de um item. Um perfil só é decisão de Eduardo Kipper de 2026-10-22
// para o MVP; o ADR-030 fala em "ao menos um". A edição não oferece perfis nem cargo superior, que ficam no menu
// Vínculos (TASK-ORG-018), com rota própria para o cargo superior
// (`updateJobTitleParent`).

import { ApiRequestError } from "@/services/http/errors";

export const JOB_TITLE_FIELD_MESSAGES = Object.freeze({
  required: "Campo obrigatório.",
  nameTaken: "Já existe um cargo com este nome no SURA.",
  // Sem texto no Conteúdo e Mensagens: provisório, no padrão de "Selecione ao
  // menos um setor para o tipo." (seção 4.5), no singular de um perfil por cargo.
  rolesRequired: "Selecione um perfil.",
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

/** Cadastro: também o perfil (RN-ORG-107 e ADR-030). */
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
 * `JobTitleInput`: só nome e descrição. Os perfis vão em
 * `replaceJobTitleRoles`, e o cargo superior não é aceito (ADR-030).
 */
export function toJobTitleInput(values) {
  const description = values.description.trim();

  return {
    name: values.name.trim(),
    ...(description ? { description } : {}),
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
// PENDENTE UX/UI (SPEC-007, plano, "Pendências", item 6): texto provisório de
// sem conexão, que as Mensagens de Estrutura Organizacional não têm (D8).
export const JOB_TITLE_OFFLINE_MESSAGE = "Sem conexão. Verifique a internet e tente novamente.";

/** Falha de rede ou tempo esgotado (SPEC-007, D8). */
export function isJobTitleOfflineError(error) {
  return (
    error?.code === "NETWORK_ERROR" || error?.code === "REQUEST_TIMEOUT" || error?.status === 0
  );
}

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

  if (isJobTitleOfflineError(error)) {
    return { message: JOB_TITLE_OFFLINE_MESSAGE };
  }

  return { message: "Não foi possível salvar. Tente novamente." };
}

/** Linhas da etapa "Revisão" (CARG 02.2), com o nome do perfil escolhido. */
export function describeJobTitleReview(values, roleOptions = []) {
  const roleNames = roleOptions
    .filter((option) => values.roles?.includes(option.value))
    .map((option) => option.label);

  return [
    ["Nome do cargo", values.name.trim()],
    ["Perfil do cargo", roleNames.join(", ")],
    ["Situação", "Ativo"],
    ["Descrição do cargo", values.description.trim()],
  ];
}
