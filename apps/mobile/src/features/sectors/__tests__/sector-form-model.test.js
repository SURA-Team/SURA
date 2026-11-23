// Validação e recusas do formulário de setor (TASK-ORG-013; SET 02.5 e 02.7).
const {
  readSectorSubmitError,
  toSectorInput,
  validateSectorForm,
} = require("@/features/sectors/sector-form-model");
const { ApiRequestError } = require("@/services/http/errors");

describe("validateSectorForm", () => {
  it("exige nome e tipo (RN-ORG-200)", () => {
    expect(validateSectorForm({ name: " ", type: "" })).toEqual({
      name: "Campo obrigatório.",
      type: "Selecione uma opção válida.",
    });
    expect(validateSectorForm({ name: "Spa", type: "operational" })).toEqual({});
  });
});

describe("toSectorInput", () => {
  it("envia só nome e tipo, sem cargos nem código", () => {
    expect(toSectorInput({ name: "  Spa ", type: "operational" })).toEqual({
      name: "Spa",
      type: "operational",
    });
  });
});

describe("readSectorSubmitError", () => {
  it("aponta o nome repetido no campo (SET 02.7)", () => {
    const error = new ApiRequestError("x", { status: 409, code: "SECTOR_ALREADY_EXISTS" });

    expect(readSectorSubmitError(error)).toEqual({
      field: "name",
      fieldMessage: "Já existe um setor com este nome.",
    });
  });

  it("aponta o campo de `VALIDATION_ERROR` e generaliza o resto", () => {
    const typeError = new ApiRequestError("x", {
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "type" },
    });
    const other = new ApiRequestError("x", { status: 500, code: "INTERNAL_SERVER_ERROR" });

    expect(readSectorSubmitError(typeError)).toEqual({
      field: "type",
      fieldMessage: "Selecione uma opção válida.",
    });
    expect(readSectorSubmitError(other)).toEqual({
      message: "Não foi possível salvar. Tente novamente.",
    });
  });
});
