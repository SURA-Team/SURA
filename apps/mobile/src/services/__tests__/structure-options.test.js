// Adaptador das opções de propriedade, setor e cargo (SPEC-019, T007;
// data-model.md, seção 7).
const {
  toFilterOptions,
  toInvitationOptions,
  toTransferOptions,
} = require("../users/structure-options");

const TREE = [
  {
    id: "p-batel",
    name: "Hotel Batel",
    sectors: [
      {
        id: "s-gov",
        name: "Governança",
        jobTitles: [{ id: "c-cam", name: "Camareira" }],
      },
      {
        id: "s-rec",
        name: "Recepção",
        jobTitles: [
          { id: "c-ger", name: "Gerente de recepção" },
          { id: "c-rec", name: "Recepcionista" },
        ],
      },
    ],
  },
  {
    id: "p-centro",
    name: "Hotel Centro",
    sectors: [
      {
        id: "s-rec",
        name: "Recepção",
        jobTitles: [{ id: "c-rec", name: "Recepcionista" }],
      },
      { id: "s-vazio", name: "Almoxarifado", jobTitles: [] },
    ],
  },
];

describe("toInvitationOptions", () => {
  it("fixed nulo vira scope vazio e a árvore é mantida", () => {
    const options = toInvitationOptions({
      fixed: { propertyId: null, sectorId: null },
      properties: TREE,
    });

    expect(options.scope).toEqual({});
    expect(options.properties).toEqual(TREE);
  });

  it("scope só com os campos não nulos", () => {
    expect(
      toInvitationOptions({ fixed: { propertyId: "p-batel", sectorId: null }, properties: [] })
        .scope,
    ).toEqual({ propertyId: "p-batel" });
    expect(
      toInvitationOptions({
        fixed: { propertyId: "p-batel", sectorId: "s-rec" },
        properties: [],
      }).scope,
    ).toEqual({ propertyId: "p-batel", sectorId: "s-rec" });
  });

  it("copia a árvore, sem campos além de id, name, sectors e jobTitles", () => {
    const options = toInvitationOptions({
      fixed: { propertyId: null, sectorId: null },
      properties: [{ ...TREE[0], extra: true }],
    });

    expect(options.properties[0]).not.toHaveProperty("extra");
    expect(options.properties[0]).not.toBe(TREE[0]);
  });
});

describe("toTransferOptions", () => {
  it("currentLink vira current", () => {
    const currentLink = {
      property: { id: "p-batel", name: "Hotel Batel" },
      sector: { id: "s-rec", name: "Recepção" },
      jobTitle: { id: "c-rec", name: "Recepcionista" },
    };

    const options = toTransferOptions({
      currentLink,
      fixed: { propertyId: "p-batel", sectorId: null },
      properties: TREE.slice(0, 1),
    });

    expect(options).toEqual({
      scope: { propertyId: "p-batel" },
      properties: TREE.slice(0, 1),
      current: currentLink,
    });
  });

  it("sem vínculo, current é null", () => {
    expect(
      toTransferOptions({
        currentLink: null,
        fixed: { propertyId: null, sectorId: null },
        properties: [],
      }).current,
    ).toBeNull();
  });
});

describe("toFilterOptions", () => {
  it("listas planas, sem repetição e em ordem alfabética", () => {
    expect(
      toFilterOptions({ fixed: { propertyId: null, sectorId: null }, properties: TREE }),
    ).toEqual({
      properties: [
        { id: "p-batel", name: "Hotel Batel" },
        { id: "p-centro", name: "Hotel Centro" },
      ],
      sectors: [
        { id: "s-vazio", name: "Almoxarifado" },
        { id: "s-gov", name: "Governança" },
        { id: "s-rec", name: "Recepção" },
      ],
      jobTitles: [
        { id: "c-cam", name: "Camareira" },
        { id: "c-ger", name: "Gerente de recepção" },
        { id: "c-rec", name: "Recepcionista" },
      ],
      // A árvore, para o painel restringir setor e cargo (USR 19.02).
      tree: toInvitationOptions({ properties: TREE }).properties,
    });
  });

  it("sem propriedades, listas vazias", () => {
    expect(toFilterOptions({ fixed: { propertyId: null, sectorId: null }, properties: [] })).toEqual(
      { properties: [], sectors: [], jobTitles: [], tree: [] },
    );
  });
});
