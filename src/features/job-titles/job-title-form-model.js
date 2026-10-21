// Formulário de cargo: valores, validação e tradução das recusas do servidor
// (TASK-ORG-013; CARG 02.1 a 02.8 e 04 a 04.3).
//
// O cargo do catálogo não tem setor (RN-ORG-201): o "Setor vinculado" dos
// frames CARG 02.1 e 04 fica de fora, e o ajuste do cadastro e da edição é da
// TASK-DOC-043. O cargo superior (ADR-030) não tem campo nos frames; a edição o
// reenvia como está.

import { ApiRequestError } from "@/services/http/errors";

export const JOB_TITLE_FIELD_MESSAGES = Object.freeze({
  required: "Campo obrigatório.",
  nameTaken: "Já existe um cargo com este nome no SURA.",
});

export const INITIAL_JOB_TITLE_FORM_VALUES = Object.freeze({ name: "", description: "" });

export function toJobTitleFormValues(jobTitle) {
  return { name: jobTitle.name ?? "", description: jobTitle.description ?? "" };
}

/** Nome obrigatório; descrição opcional (RN-ORG-108). */
export function validateJobTitleForm(values) {
  return values.name.trim() ? {} : { name: JOB_TITLE_FIELD_MESSAGES.required };
}

/**
 * `JobTitleInput`. Na edição, `parentJobTitleId` vai como está: ausente, ele
 * levaria o cargo ao topo da árvore (ADR-030).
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

/** Linhas da etapa "Revisão" (CARG 02.2), sem o setor. */
export function describeJobTitleReview(values) {
  return [
    ["Nome do cargo", values.name.trim()],
    ["Situação", "Ativo"],
    ["Descrição do cargo", values.description.trim()],
  ];
}
