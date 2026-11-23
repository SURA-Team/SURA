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
  it("tem exatamente os três status válidos", () => {
    expect(PROPERTY_STATUS_VALUES).toEqual([
      "active",
      "implementation",
      "inactive",
    ]);
  });

  it("rotula cada status", () => {
    expect(PROPERTY_STATUS_LABELS).toEqual({
      active: "Ativa",
      implementation: "Em implantação",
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

  it("exercita os três status na listagem", () => {
    const usedStatuses = new Set(MOCK_PROPERTIES.map((item) => item.status));

    expect([...usedStatuses].sort()).toEqual([
      PROPERTY_STATUS.ACTIVE,
      PROPERTY_STATUS.IMPLEMENTATION,
      PROPERTY_STATUS.INACTIVE,
    ].sort());
  });
});

describe("opções de status do formulário", () => {
  it("oferece os três status, rotulados como o card da listagem", async () => {
    const { statuses } = await getPropertyFormOptions();

    expect(statuses).toEqual([
      { label: "Ativa", value: "active" },
      { label: "Em implantação", value: "implementation" },
      { label: "Inativa", value: "inactive" },
    ]);
  });
});
