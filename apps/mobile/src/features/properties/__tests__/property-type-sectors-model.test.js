// Regras de tela dos setores do tipo de propriedade (seção 5.6 da especificação
// de UX/UI e seção 4.5 das Mensagens; ADR-017; TASK-ORG-006, TASK-ORG-012 e
// TASK-ORG-018). A seleção, o contador e o conflito ficam em `features/links`.
import { typeSectorsErrorMessage } from "../property-type-sectors-model";

describe("typeSectorsErrorMessage", () => {
  it("usa os textos da seção 4.5 das Mensagens", () => {
    expect(typeSectorsErrorMessage({ status: 400, code: "VALIDATION_ERROR" })).toMatch(
      /^Um dos setores selecionados não existe mais/,
    );
    expect(typeSectorsErrorMessage({ status: 403, code: "FORBIDDEN" })).toMatch(
      /^Você não tem permissão para um dos setores selecionados/,
    );
    expect(typeSectorsErrorMessage({ status: 500 })).toBe(
      "Não foi possível salvar os setores do tipo. Tente novamente em instantes.",
    );
  });
});
