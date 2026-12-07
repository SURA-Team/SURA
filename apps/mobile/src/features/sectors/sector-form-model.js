// Formulário de setor: valores, validação e tradução das recusas do servidor
// (TASK-ORG-013; SET 02.1 a 02.8 e 04.1 a 04.7).
//
// O cadastro não pede cargos (RN-ORG-200): a etapa "Cargos" dos frames sai do
// cadastro com o menu Vínculos (TASK-DOC-043), e restam "Dados" e "Revisão".

import { ApiRequestError } from "@/services/http/errors";
import { getSectorTypeLabel } from "@/features/sectors/sector-presentation";

export const SECTOR_FIELD_MESSAGES = Object.freeze({
  required: "Campo obrigatório.",
  invalidOption: "Selecione uma opção válida.",
  nameTaken: "Já existe um setor com este nome.",
});

export const INITIAL_SECTOR_FORM_VALUES = Object.freeze({ name: "", type: "" });

export function toSectorFormValues(sector) {
  return { name: sector.name ?? "", type: sector.type ?? "" };
}

/** Nome e tipo obrigatórios (RN-ORG-200), no formato `{ campo: mensagem }`. */
export function validateSectorForm(values) {
  const errors = {};

  if (!values.name.trim()) errors.name = SECTOR_FIELD_MESSAGES.required;
  if (!values.type) errors.type = SECTOR_FIELD_MESSAGES.invalidOption;

  return errors;
}

/** Entrada de `createSector` e de `updateSector`, sem `jobTitleIds`. */
export function toSectorInput(values) {
  return { name: values.name.trim(), type: values.type };
}

export function hasSectorChanges(values, savedValues) {
  return values.name.trim() !== savedValues.name.trim() || values.type !== savedValues.type;
}

/**
 * Traduz a recusa do servidor para o formulário:
 *
 * - `SECTOR_ALREADY_EXISTS` aponta o nome (SET 02.7);
 * - `VALIDATION_ERROR` com `details.field` igual a `name` ou `type` aponta o
 *   campo;
 * - o resto vira uma mensagem geral.
 *
 * Devolve `{ field, fieldMessage, message }`.
 */
// PENDENTE UX/UI (SPEC-006, plano, "Pendências", item 7): texto provisório de
// sem conexão, que as Mensagens de Estrutura Organizacional não têm (D11).
export const SECTOR_OFFLINE_MESSAGE = "Sem conexão. Verifique a internet e tente novamente.";

export function readSectorSubmitError(error) {
  if (!(error instanceof ApiRequestError)) {
    return { message: "Não foi possível salvar. Tente novamente." };
  }

  if (error.code === "SECTOR_ALREADY_EXISTS") {
    return { field: "name", fieldMessage: SECTOR_FIELD_MESSAGES.nameTaken };
  }

  if (error.code === "VALIDATION_ERROR") {
    const field = error.details?.field;

    if (field === "name") return { field, fieldMessage: SECTOR_FIELD_MESSAGES.required };
    if (field === "type") return { field, fieldMessage: SECTOR_FIELD_MESSAGES.invalidOption };

    return { message: "Confira os campos preenchidos e tente de novo." };
  }

  if (error.status === 0 || error.code === "NETWORK_ERROR") {
    return { message: SECTOR_OFFLINE_MESSAGE };
  }

  return { message: "Não foi possível salvar. Tente novamente." };
}

/** Campos que a outra pessoa mudou, para o "Ver alterações" do conflito. */
export function describeSectorChanges(before, after) {
  if (!before || !after) return [];

  const changes = [];
  if (before.name !== after.name) changes.push("nome");
  if (before.type !== after.type) changes.push("tipo");
  if (before.status !== after.status) changes.push("situação");

  return changes;
}

/** Linhas da etapa "Revisão". */
export function describeSectorReview(values) {
  return [
    ["Nome do setor", values.name.trim()],
    ["Tipo do setor", getSectorTypeLabel(values.type)],
    ["Situação", "Ativo"],
  ];
}
