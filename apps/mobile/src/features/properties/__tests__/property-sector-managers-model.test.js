// Regras de tela da edição dos responsáveis do setor na propriedade (SPEC-009,
// T036): limite de 5, principal obrigatório com dois ou mais, um único vira o
// principal e "Tornar principal". O servidor confere tudo de novo.
const {
  PROPERTY_SECTOR_MANAGERS_LIMIT,
  SECTOR_MANAGERS_PROBLEMS,
  addSectorManager,
  canAddSectorManager,
  findSectorManagersProblem,
  hasSectorManagersChanges,
  removeSectorManager,
  setPrimarySectorManager,
  toSectorManagersDraft,
  toSectorManagersInput,
} = require("../property-sector-managers-model");

function person(id, extra = {}) {
  return { id, name: `Pessoa ${id}`, ...extra };
}

function draftOf(...items) {
  return items.map(([userId, primary]) => ({
    userId,
    name: null,
    jobTitleName: null,
    primary,
  }));
}

describe("rascunho dos responsáveis do setor na propriedade", () => {
  it("monta o rascunho a partir da lista do contrato, com o nome omitido", () => {
    expect(
      toSectorManagersDraft([
        { id: "u1", name: "Ana", primary: true },
        { id: "u2", primary: false },
      ]),
    ).toEqual([
      { userId: "u1", name: "Ana", jobTitleName: null, primary: true },
      { userId: "u2", name: null, jobTitleName: null, primary: false },
    ]);
  });

  it("a primeira pessoa escolhida é o principal, com o cargo da busca", () => {
    const draft = addSectorManager([], person("u1", { jobTitle: { id: "jt", name: "Recepcionista" } }));

    expect(draft).toEqual([
      { userId: "u1", name: "Pessoa u1", jobTitleName: "Recepcionista", primary: true },
    ]);
  });

  it("as seguintes entram como adicionais e não se repetem", () => {
    let draft = addSectorManager([], person("u1"));
    draft = addSectorManager(draft, person("u2"));
    draft = addSectorManager(draft, person("u2"));

    expect(draft.map(({ userId, primary }) => [userId, primary])).toEqual([
      ["u1", true],
      ["u2", false],
    ]);
  });

  it("com 5, não acrescenta mais ninguém", () => {
    let draft = [];
    for (const id of ["u1", "u2", "u3", "u4", "u5"]) draft = addSectorManager(draft, person(id));

    expect(draft).toHaveLength(PROPERTY_SECTOR_MANAGERS_LIMIT);
    expect(canAddSectorManager(draft)).toBe(false);
    expect(addSectorManager(draft, person("u6"))).toBe(draft);
  });

  it("\"Tornar principal\" mantém o anterior como adicional", () => {
    const draft = setPrimarySectorManager(draftOf(["u1", true], ["u2", false]), "u2");

    expect(draft.map(({ userId, primary }) => [userId, primary])).toEqual([
      ["u1", false],
      ["u2", true],
    ]);
  });

  it("quem sobra sozinho vira o principal", () => {
    const draft = removeSectorManager(draftOf(["u1", true], ["u2", false]), "u1");

    expect(draft).toEqual(draftOf(["u2", true]));
  });

  it("sem o principal e com dois ou mais restantes, ninguém é promovido", () => {
    const draft = removeSectorManager(draftOf(["u1", true], ["u2", false], ["u3", false]), "u1");

    expect(draft.every((manager) => !manager.primary)).toBe(true);
    expect(findSectorManagersProblem(draft)).toBe(SECTOR_MANAGERS_PROBLEMS.PRIMARY_REQUIRED);
  });

  it("vazia ou com um único item, a lista pode ser salva", () => {
    expect(findSectorManagersProblem([])).toBeNull();
    expect(findSectorManagersProblem(draftOf(["u1", false]))).toBeNull();
  });

  it("com dois ou mais, exige exatamente um principal", () => {
    expect(findSectorManagersProblem(draftOf(["u1", true], ["u2", false]))).toBeNull();
    expect(findSectorManagersProblem(draftOf(["u1", true], ["u2", true]))).toBe(
      SECTOR_MANAGERS_PROBLEMS.PRIMARY_REQUIRED,
    );
  });

  it("mais de 5 não pode ser salvo", () => {
    const draft = draftOf(["u1", true], ["u2", false], ["u3", false], ["u4", false], ["u5", false], ["u6", false]);

    expect(findSectorManagersProblem(draft)).toBe(SECTOR_MANAGERS_PROBLEMS.LIMIT);
  });

  it("envia só `userId` e `primary`, e o único como principal", () => {
    expect(toSectorManagersInput([{ userId: "u1", name: "Ana", jobTitleName: "x", primary: false }])).toEqual([
      { userId: "u1", primary: true },
    ]);
    expect(toSectorManagersInput(draftOf(["u1", false], ["u2", true]))).toEqual([
      { userId: "u1", primary: false },
      { userId: "u2", primary: true },
    ]);
  });

  it("a mesma lista com o mesmo principal, em outra ordem, não é mudança", () => {
    const saved = draftOf(["u1", true], ["u2", false]);

    expect(hasSectorManagersChanges(draftOf(["u2", false], ["u1", true]), saved)).toBe(false);
    expect(hasSectorManagersChanges(setPrimarySectorManager(saved, "u2"), saved)).toBe(true);
    expect(hasSectorManagersChanges([], saved)).toBe(true);
  });
});
