// Opções do filtro de usuários vindas do servidor (SPEC-019, história 3; T034):
// estado da carga, restrição de setor e cargo e dicas do USR 19.02.
const {
  OPTIONS_STATE,
  getEmptyOptionFields,
  getOptionsState,
} = require("../structure-options-state");
const { changeFilterOption, narrowFilterOptions } = require("../user-filter-options");

const TREE = [
  {
    id: "p1",
    name: "Hotel Batel",
    sectors: [{ id: "s1", name: "Recepção", jobTitles: [{ id: "j1", name: "Recepcionista" }] }],
  },
  {
    id: "p2",
    name: "Hotel Centro",
    sectors: [
      { id: "s1", name: "Recepção", jobTitles: [{ id: "j3", name: "Concierge" }] },
      { id: "s2", name: "Cozinha", jobTitles: [{ id: "j2", name: "Cozinheiro" }] },
    ],
  },
];
const OPTIONS = {
  properties: [
    { id: "p1", name: "Hotel Batel" },
    { id: "p2", name: "Hotel Centro" },
  ],
  sectors: [
    { id: "s2", name: "Cozinha" },
    { id: "s1", name: "Recepção" },
  ],
  jobTitles: [
    { id: "j3", name: "Concierge" },
    { id: "j2", name: "Cozinheiro" },
    { id: "j1", name: "Recepcionista" },
  ],
  tree: TREE,
};
const ids = (items) => items.map((item) => item.id);

describe("getOptionsState", () => {
  it("separa carregando, pronto, sem permissão, indisponível e sem internet", () => {
    expect(getOptionsState({ isLoading: true })).toBe(OPTIONS_STATE.LOADING);
    expect(getOptionsState({ data: OPTIONS })).toBe(OPTIONS_STATE.READY);
    expect(getOptionsState({ error: { code: "FORBIDDEN", status: 403 } })).toBe(
      OPTIONS_STATE.FORBIDDEN,
    );
    expect(getOptionsState({ error: { code: "SERVICE_UNAVAILABLE", status: 503 } })).toBe(
      OPTIONS_STATE.UNAVAILABLE,
    );
    expect(getOptionsState({ error: { code: "NETWORK_ERROR", status: 0 } })).toBe(
      OPTIONS_STATE.OFFLINE,
    );
  });
});

describe("getEmptyOptionFields", () => {
  it("só conta setor e cargo depois de escolhido o campo de cima", () => {
    const empty = { properties: [], sectors: [], jobTitles: [] };
    expect(getEmptyOptionFields(empty, {})).toEqual({ propertyId: true });
    expect(
      getEmptyOptionFields({ ...empty, properties: [{}] }, { propertyId: "p1", sectorId: "s1" }),
    ).toEqual({ sectorId: true, jobTitleId: true });
  });
});

describe("narrowFilterOptions", () => {
  it("sem escolha, oferece tudo e só a dica da propriedade", () => {
    const narrowed = narrowFilterOptions(OPTIONS, {});
    expect(ids(narrowed.sectors)).toEqual(["s2", "s1"]);
    expect(ids(narrowed.jobTitles)).toEqual(["j3", "j2", "j1"]);
    expect(narrowed.hints).toEqual({ properties: "Só propriedades ativas que você pode ver." });
  });

  it("com propriedade e setor, restringe e mostra as dicas do USR 19.02", () => {
    const narrowed = narrowFilterOptions(OPTIONS, { propertyId: "p2", sectorId: "s1" });
    expect(ids(narrowed.sectors)).toEqual(["s2", "s1"]);
    expect(ids(narrowed.jobTitles)).toEqual(["j3"]);
    expect(narrowed.hints).toMatchObject({
      sectors: "Setores do Hotel Centro.",
      jobTitles: "Cargos da Recepção.",
    });
  });

  it("com o setor em várias propriedades e nenhuma escolhida, junta os cargos de todas", () => {
    expect(ids(narrowFilterOptions(OPTIONS, { sectorId: "s1" }).jobTitles)).toEqual(["j3", "j1"]);
  });

  it("sem a árvore, usa as listas planas", () => {
    const { tree: _tree, ...flat } = OPTIONS;
    expect(narrowFilterOptions(flat, { propertyId: "p1" }).sectors).toBe(flat.sectors);
  });
});

describe("changeFilterOption", () => {
  it("solta setor e cargo que deixam de ser da propriedade escolhida", () => {
    const draft = { propertyId: "p2", sectorId: "s2", jobTitleId: "j2" };
    expect(changeFilterOption(OPTIONS, draft, "propertyId", "p1")).toEqual({
      propertyId: "p1",
      sectorId: "",
      jobTitleId: "",
    });
  });

  it("mantém o setor que continua valendo e solta só o cargo", () => {
    const draft = { propertyId: "p2", sectorId: "s1", jobTitleId: "j3" };
    expect(changeFilterOption(OPTIONS, draft, "propertyId", "p1")).toEqual({
      propertyId: "p1",
      sectorId: "s1",
      jobTitleId: "",
    });
  });
});
