process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const {
  PROPERTY_STATUS,
  PROPERTY_STATUS_LABELS,
  PROPERTY_STATUS_VALUES,
  getPropertyFormOptions,
} = require("../properties/properties-service");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");

describe("vocabulário de status", () => {
  it("tem só Ativa e Inativa (ADR-037; SPEC-005, história 1, cenário 5)", () => {
    expect(PROPERTY_STATUS_VALUES).toEqual(["active", "inactive"]);
    expect(PROPERTY_STATUS.IMPLEMENTATION).toBeUndefined();
  });

  it("rotula cada status", () => {
    expect(PROPERTY_STATUS_LABELS).toEqual({
      active: "Ativa",
      inactive: "Inativa",
    });
  });

  it("não conhece mais o status antigo", () => {
    expect(PROPERTY_STATUS_VALUES).not.toContain("review");
    expect(PROPERTY_STATUS_LABELS.review).toBeUndefined();
  });
});

describe("fixtures da listagem", () => {
  it("só produz status válidos", () => {
    const usedStatuses = new Set(MOCK_PROPERTIES.map((item) => item.status));

    usedStatuses.forEach((status) => {
      expect(PROPERTY_STATUS_VALUES).toContain(status);
    });
  });

  it("não produz mais o status antigo", () => {
    expect(MOCK_PROPERTIES.some((item) => item.status === "review")).toBe(false);
  });

  it("exercita as duas situações na listagem (ADR-037)", () => {
    const usedStatuses = new Set(MOCK_PROPERTIES.map((item) => item.status));

    expect([...usedStatuses].sort()).toEqual(
      [PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.INACTIVE].sort(),
    );
  });
});

describe("opções do formulário", () => {
  it("não oferecem a lista de situações (ADR-037, item 4; SPEC-005, cenário 5)", async () => {
    const options = await getPropertyFormOptions();

    expect(options.statuses).toBeUndefined();
    expect(JSON.stringify(options)).not.toContain("implementation");
  });
});
