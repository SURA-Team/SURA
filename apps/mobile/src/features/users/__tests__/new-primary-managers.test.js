// Modelo da escolha do novo principal na inativação e na transferência
// (SPEC-013, T078; FR-013, research D12).
const {
  keepValidChoices,
  lastManagerPropertyNames,
  missingPrimaryChoices,
  primaryBlocksFrom,
  toPrimaryManagers,
} = require("../new-primary-managers");

const BLOCKS = [
  { propertyId: "p1", propertyName: "Hotel A", remainingManagers: [{ id: "u2" }, { id: "u3" }] },
  { propertyId: "p2", propertyName: "Hotel B", remainingManagers: [{ id: "u3" }] },
];

describe("primaryBlocksFrom", () => {
  it("lê `details.properties` e descarta o que não tem responsável que fica", () => {
    const error = {
      details: {
        properties: [
          ...BLOCKS,
          { propertyId: "p3", propertyName: "Hotel C" },
          { propertyName: "Sem id", remainingManagers: [] },
        ],
      },
    };

    expect(primaryBlocksFrom(error)).toEqual(BLOCKS);
  });

  it("sem detalhes, nenhum bloco", () => {
    expect(primaryBlocksFrom({})).toEqual([]);
    expect(primaryBlocksFrom(null)).toEqual([]);
  });
});

describe("escolhas", () => {
  it("diz quais propriedades ainda estão sem o novo principal", () => {
    expect(missingPrimaryChoices(BLOCKS, {})).toEqual(["p1", "p2"]);
    expect(missingPrimaryChoices(BLOCKS, { p1: "u2" })).toEqual(["p2"]);
    expect(missingPrimaryChoices(BLOCKS, { p1: "u2", p2: "u3" })).toEqual([]);
  });

  it("monta `primaryManagers` na ordem dos blocos", () => {
    expect(toPrimaryManagers(BLOCKS, { p2: "u3", p1: "u2" })).toEqual([
      { propertyId: "p1", userId: "u2" },
      { propertyId: "p2", userId: "u3" },
    ]);
  });

  it("mantém só o que ainda vale depois de um novo 409", () => {
    const next = [{ propertyId: "p1", propertyName: "Hotel A", remainingManagers: [{ id: "u3" }] }];

    expect(keepValidChoices(next, { p1: "u3", p2: "u3" })).toEqual({ p1: "u3" });
    expect(keepValidChoices(next, { p1: "u2" })).toEqual({});
  });
});

describe("lastManagerPropertyNames", () => {
  it("usa `details.properties` do 409 do último responsável (research D11)", () => {
    expect(
      lastManagerPropertyNames({
        details: { propertyIds: ["p1"], properties: [{ propertyId: "p1", propertyName: "Hotel A" }] },
      }),
    ).toEqual(["Hotel A"]);
    expect(lastManagerPropertyNames({ details: { propertyIds: ["p1"] } })).toEqual([]);
  });
});
