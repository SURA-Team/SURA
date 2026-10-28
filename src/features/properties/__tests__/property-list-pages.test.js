// Carregamento acumulado da lista de propriedades (TASK-ORG-029; PROP 01).
const {
  PROPERTY_LIST_PAGE_SIZE,
  formatLoadMoreLabel,
  formatLoadedSummary,
  hasMoreProperties,
  mergePropertyPages,
} = require("../property-list-pages");

describe("carregamento acumulado da lista de propriedades", () => {
  it("carrega 10 propriedades por vez", () => {
    expect(PROPERTY_LIST_PAGE_SIZE).toBe(10);
  });

  it("junta a página seguinte às já carregadas, na ordem", () => {
    expect(
      mergePropertyPages([{ id: "a" }, { id: "b" }], [{ id: "c" }]).map((item) => item.id),
    ).toEqual(["a", "b", "c"]);
  });

  it("não repete a última página quando o servidor a devolve de novo", () => {
    expect(
      mergePropertyPages([{ id: "a" }, { id: "b" }], [{ id: "b" }]).map((item) => item.id),
    ).toEqual(["a", "b"]);
  });

  it("monta \"Mostrando X de Y propriedades\"", () => {
    expect(formatLoadedSummary(10, 70)).toBe("Mostrando 10 de 70 propriedades");
  });

  it("\"Mostrar mais N\" diz quantas a próxima carga traz, até 10", () => {
    expect(formatLoadMoreLabel(10, 70)).toBe("Mostrar mais 10");
    expect(formatLoadMoreLabel(10, 15)).toBe("Mostrar mais 5");
  });

  it("oferece \"Mostrar mais\" só enquanto faltam propriedades", () => {
    expect(hasMoreProperties(10, 70)).toBe(true);
    expect(hasMoreProperties(70, 70)).toBe(false);
  });
});
