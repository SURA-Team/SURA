// Formulário de cargo: valores, validação e tradução das recusas do servidor
// (TASK-ORG-013; CARG 02.1 a 02.8 e 04 a 04.3; seção 7.2 da especificação de
// UX/UI).
//
// O cargo do catálogo não tem setor (RN-ORG-201). O cadastro pede ao menos um
// perfil, sem o `admin`, gravado na segunda etapa (`replaceJobTitleRoles`,
// ADR-030); os perfis são escolhidos numa folha de seleção múltipla (SPEC-007,
// D16). A edição não oferece perfis nem cargo superior, que ficam no menu
// Vínculos (TASK-ORG-018), com rota própria para o cargo superior
// (`updateJobTitleParent`).

import { ApiRequestError } from "@/services/http/errors";

// Textos dos erros de campo como no CARG 07.19 e 07.21 (conferência com o
// Figma de 2026-12-11; SPEC-007, D18). O nome vale também para a edição, que
// não tem frame: é o mesmo campo.
export const JOB_TITLE_FIELD_MESSAGES = Object.freeze({
  required: "Informe o nome do cargo.",
  nameTaken: "Já existe um cargo com este nome no SURA.",
  rolesRequired: "Escolha pelo menos um perfil.",
});

/**
 * Aviso do topo do cartão "Dados do cargo" (CARG 07.19): só para campos que a
 * pessoa precisa preencher. O nome já usado (CARG 07.21) mostra só o erro do
 * campo, sem o aviso.
 */
export function formatJobTitleFormNotice(errors) {
  const fields = Object.keys(errors).filter(
    (field) => errors[field] !== JOB_TITLE_FIELD_MESSAGES.nameTaken,
  );

  if (fields.length === 0) return null;
  return fields.length === 1
    ? "Preencha o campo destacado para continuar."
    : "Preencha os campos destacados para continuar.";
}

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

/**
 * Perfis oferecidos no cadastro: todos, menos os protegidos, como o `admin`. A
 * folha mostra só o nome de cada perfil (CARG 07.15).
 */
export function toRoleOptions(roles = []) {
  return roles
    .filter((role) => !role.protected)
    .map((role) => ({ label: role.name, value: role.code }));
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
// Aviso da edição na falha de rede ao salvar. A edição não tem frame de sem
// conexão: o texto segue o da DEC-031 q3, que a DEC-096 q3 trocou só nas
// faixas desenhadas. PENDENTE (UX/UI): texto próprio da edição, se houver.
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

/** Dados da etapa "Revisão" (CARG 02.2), com o nome do perfil escolhido. */
export function describeJobTitleReview(values, roleOptions = []) {
  const roleNames = roleOptions
    .filter((option) => values.roles?.includes(option.value))
    .map((option) => option.label);

  return {
    name: values.name.trim(),
    roleNames,
    description: values.description.trim(),
  };
}
