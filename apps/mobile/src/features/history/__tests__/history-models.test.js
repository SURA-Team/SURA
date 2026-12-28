// Modelos do histórico da estrutura (SPEC-012, T036; cenários 2.1, 2.2 e 2.3):
// textos de cada ação, campo, origem e nome ausente, e os filtros de período e de
// tipo de evento.
const {
  HISTORY_SUBJECTS,
  describeHistoryChange,
  describeHistoryEntry,
  formatHistorySummary,
  groupHistoryByDay,
} = require("../history-presentation");
const {
  EMPTY_HISTORY_FILTERS,
  HISTORY_PERIODS,
  PERIOD_ORDER_ERROR,
  describePeriod,
  findPeriodErrors,
  formatApplyLabel,
  formatClearLabel,
  formatFiltersLabel,
  getDefaultHistoryFilters,
  getHistoryActionOptions,
  hasActiveFilters,
  hasPeriodError,
  isSameFilters,
  normalizeFilters,
  toHistoryQuery,
  toggleAction,
  togglePeriod,
} = require("../history-filters");
const { HISTORY_ORIGIN_LABELS } = require("@/services/history/history-service");

const { PROPERTY, SECTOR, JOB_TITLE, PROPERTY_SECTOR } = HISTORY_SUBJECTS;
const UNAVAILABLE = "Nome indisponível no momento";

function entry(overrides = {}) {
  return {
    id: "item-1",
    occurredAt: new Date(2026, 11, 14, 14, 32).toISOString(),
    action: "updated",
    actor: { id: "user-1", name: "Julio Souza" },
    changes: [],
    reason: null,
    ...overrides,
  };
}

function change(field, previousValue, newValue) {
  return { field, previousValue, newValue };
}

function references(field, previous, next) {
  return {
    ...change(
      field,
      previous.map(([id]) => id),
      next.map(([id]) => id),
    ),
    previousReferences: previous.map(([id, name]) => ({ id, name })),
    newReferences: next.map(([id, name]) => ({ id, name })),
  };
}

function titleOf(overrides, subject = PROPERTY) {
  return describeHistoryEntry(entry(overrides), subject).title;
}

const COMPRAS = ["s1", "Compras"];
const COPA = ["s2", "Copa"];
const LAZER = ["s3", "Lazer"];
const ANA = ["u1", "Ana Souza"];
const BIA = ["u2", "Bia Lima"];
const ROBERTO = ["u3", "Roberto Lima"];

describe("describeHistoryEntry: títulos", () => {
  it.each([
    [PROPERTY, "created", "Julio Souza cadastrou a propriedade"],
    [SECTOR, "created", "Julio Souza cadastrou o setor"],
    [JOB_TITLE, "created", "Julio Souza cadastrou o cargo"],
    [PROPERTY_SECTOR, "created", "Julio Souza cadastrou o setor"],
    [PROPERTY, "inactivated", "Julio Souza inativou a propriedade"],
    [JOB_TITLE, "activated", "Julio Souza reativou o cargo"],
    [PROPERTY, "managersChanged", "Julio Souza trocou os responsáveis"],
    [PROPERTY_SECTOR, "managersChanged", "Julio Souza alterou os responsáveis"],
  ])("%s, %s: %s", (subject, action, title) => {
    expect(titleOf({ action }, subject)).toBe(title);
  });

  it("a edição diz o que mudou quando é só o nome ou só o contato", () => {
    expect(titleOf({ changes: [change("name", "A", "B")] }, SECTOR)).toBe(
      "Julio Souza renomeou o setor",
    );
    expect(titleOf({ changes: [change("phone", "1", "2"), change("email", "a", "b")] })).toBe(
      "Julio Souza editou o contato",
    );
    expect(titleOf({ changes: [change("name", "A", "B"), change("email", "a", "b")] })).toBe(
      "Julio Souza editou a propriedade",
    );
    // HIST 12.03.
    expect(titleOf({ changes: [change("description", "A", "B")] }, JOB_TITLE)).toBe(
      "Julio Souza editou a descrição",
    );
  });

  it("a foto trocada tem texto e ícone próprios; incluída ou retirada, é uma edição (HIST 12.01)", () => {
    const replaced = entry({
      changes: [change("photoFileId", "f1", "f2"), change("photoDescription", null, "Fachada")],
    });

    expect(describeHistoryEntry(replaced, PROPERTY)).toEqual(
      expect.objectContaining({ title: "Julio Souza trocou a foto da propriedade", icon: "image" }),
    );
    expect(titleOf({ changes: [change("photoFileId", null, "f2")] })).toBe(
      "Julio Souza editou a propriedade",
    );
    expect(
      titleOf({ changes: [change("photoFileId", "f1", "f2"), change("name", "A", "B")] }),
    ).toBe("Julio Souza editou a propriedade");
  });

  it.each([
    [PROPERTY, references("sectors", [COPA], [COPA, COMPRAS]), "vinculou o setor Compras"],
    [PROPERTY, references("sectors", [COPA, COMPRAS], [COPA]), "desvinculou o setor Compras"],
    [PROPERTY, references("sectors", [COPA], [COMPRAS, LAZER]), "mudou os setores da propriedade"],
    [PROPERTY, references("sectors", [], [["s9", null]]), "mudou os setores da propriedade"],
    [SECTOR, change("propertyTypes", [], ["hotel"]), "incluiu o setor no tipo Hotéis"],
    [SECTOR, change("propertyTypes", ["headquarters"], []), "retirou o setor do tipo Sedes"],
    [SECTOR, change("propertyTypes", [], ["novo"]), "mudou os tipos de propriedade do setor"],
    [SECTOR, references("jobTitles", [], [["c1", "Camareira"]]), "mudou os cargos do setor"],
    [
      PROPERTY_SECTOR,
      references("jobTitles", [], [["c1", "Camareira"]]),
      "editou os cargos do setor",
    ],
    [JOB_TITLE, references("sectors", [], [COPA]), "incluiu o cargo no setor Copa"],
    [JOB_TITLE, references("sectors", [COPA], []), "retirou o cargo do setor Copa"],
    [JOB_TITLE, change("parentJobTitleId", "c1", "c2"), "trocou o cargo superior"],
    [JOB_TITLE, change("outroVinculo", "c1", "c2"), "mudou os vínculos"],
  ])("vínculo em %s: %#", (subject, linkChange, action) => {
    expect(titleOf({ action: "linksChanged", changes: [linkChange] }, subject)).toBe(
      `Julio Souza ${action}`,
    );
  });

  it("sem o nome de quem fez, mostra o rótulo da ação e diz que o nome está indisponível", () => {
    const item = describeHistoryEntry(
      entry({ action: "managersChanged", actor: { id: "user-9", name: null } }),
      PROPERTY,
    );

    expect(item.title).toBe("Troca de responsáveis");
    expect(item.byline).toBe(`${UNAVAILABLE} · 14:32`);
    expect(JSON.stringify(item)).not.toContain("user-9");
  });

  it("ação desconhecida tem texto neutro, sem o código", () => {
    const item = describeHistoryEntry(entry({ action: "merged" }), PROPERTY);

    expect(item).toMatchObject({ title: "Alteração registrada", icon: "clock-outline" });
    expect(titleOf({ action: "toString" })).toBe("Alteração registrada");
  });

  it("o efeito automático que só encerra responsáveis diz de quem (PROP 09.30)", () => {
    const ended = entry({
      action: "managersChanged",
      origin: "userTransferred",
      changes: [references("managers", [ROBERTO, ANA], [ANA])],
    });

    expect(describeHistoryEntry(ended, PROPERTY_SECTOR)).toMatchObject({
      title: "Responsabilidade de Roberto Lima encerrada",
      icon: "x-circle",
      byline: "Julio Souza · 14:32",
      reason: "Motivo: Transferência do responsável",
    });
    // Sem o nome gravado e com mais de um.
    expect(
      titleOf({ ...ended, changes: [references("managers", [["u9", null]], [])] }, PROPERTY),
    ).toBe("Responsabilidade encerrada");
    expect(titleOf({ ...ended, changes: [references("managers", [ROBERTO, ANA], [])] })).toBe(
      "Responsabilidades encerradas",
    );
    // Quem foi substituído não é só encerramento.
    expect(titleOf({ ...ended, changes: [references("managers", [ROBERTO], [ANA])] })).toBe(
      "Julio Souza trocou os responsáveis",
    );
  });
});

describe("describeHistoryEntry: motivo e origem", () => {
  it("mostra o motivo digitado e, sem ele, a causa do efeito automático", () => {
    expect(describeHistoryEntry(entry({ reason: "Reforma" }), PROPERTY).reason).toBe(
      "Motivo: Reforma",
    );
    for (const [origin, label] of Object.entries(HISTORY_ORIGIN_LABELS)) {
      expect(describeHistoryEntry(entry({ origin }), PROPERTY).reason).toBe(`Motivo: ${label}`);
    }
    expect(describeHistoryEntry(entry(), PROPERTY).reason).toBeNull();
  });

  it("origem desconhecida tem texto neutro", () => {
    expect(describeHistoryEntry(entry({ origin: "bulkImport" }), PROPERTY).reason).toBe(
      "Motivo: Alteração automática",
    );
  });
});

describe("describeHistoryChange", () => {
  it.each([
    ["name", PROPERTY, "Sede A", "Sede B", "Nome da propriedade", "Sede A", "Sede B"],
    ["name", JOB_TITLE, "A", "B", "Nome do cargo", "A", "B"],
    ["description", JOB_TITLE, null, "Atende", "Descrição do cargo", "(vazio)", "Atende"],
    [
      "document",
      PROPERTY,
      "11222333000181",
      "46905193000120",
      "CNPJ",
      "11.222.333/0001-81",
      "46.905.193/0001-20",
    ],
    ["zipCode", PROPERTY, "80010000", "80020100", "CEP", "80010-000", "80020-100"],
    [
      "phone",
      PROPERTY,
      "4133330100",
      "41999990001",
      "Telefone de contato",
      "(41) 3333-0100",
      "(41) 99999-0001",
    ],
    ["notes", PROPERTY, "Reforma", null, "Observações", "Reforma", "(vazio)"],
    ["type", SECTOR, "operational", "support", "Tipo do setor", "Operacional", "Suporte"],
    ["type", PROPERTY_SECTOR, "xyz", "support", "Tipo do setor", "Não informado", "Suporte"],
    [
      "propertyTypes",
      SECTOR,
      ["hotel", "headquarters"],
      ["novo"],
      "Tipos de propriedade",
      "Hotéis, Sedes",
      "Tipo não informado",
    ],
  ])("%s em %s", (field, subject, previous, next, label, before, after) => {
    expect(describeHistoryChange(change(field, previous, next), subject)).toEqual({
      field,
      label,
      before,
      after,
    });
  });

  it("referências mostram os nomes gravados no item, nunca o identificador", () => {
    expect(
      describeHistoryChange(references("sectors", [COPA], [COPA, ["s9", null]]), PROPERTY),
    ).toMatchObject({ label: "Setores", before: "Copa", after: `Copa, ${UNAVAILABLE}` });
    // Sem a lista de nomes, que é opcional no contrato.
    expect(
      describeHistoryChange(change("parentJobTitleId", null, "cargo-2"), JOB_TITLE),
    ).toMatchObject({ label: "Cargo superior", before: "(vazio)", after: UNAVAILABLE });
  });

  describe("com o principal gravado no item (D17)", () => {
    function withPrimary(previous, next, previousPrimaryId, newPrimaryId) {
      return { ...references("managers", previous, next), previousPrimaryId, newPrimaryId };
    }

    it("marca quem o item diz ser o principal, e não o primeiro da lista", () => {
      expect(
        describeHistoryChange(withPrimary([ANA], [BIA, ANA], ANA[0], BIA[0]), PROPERTY),
      ).toMatchObject({ before: "Ana Souza (principal)", after: "Bia Lima (principal), Ana Souza" });
    });

    it("lista sem principal fica sem a marca, com ou sem origem", () => {
      const ended = withPrimary([ROBERTO, ANA, BIA], [ANA, BIA], ROBERTO[0], null);

      expect(describeHistoryChange(ended, PROPERTY_SECTOR).after).toBe("Ana Souza, Bia Lima");
      expect(describeHistoryChange(ended, PROPERTY_SECTOR, "userInactivated").before).toBe(
        "Roberto Lima (principal), Ana Souza, Bia Lima",
      );
    });

    it("definir o principal numa lista que não tinha", () => {
      expect(
        describeHistoryChange(withPrimary([ANA, BIA], [ANA, BIA], null, ANA[0]), PROPERTY_SECTOR),
      ).toMatchObject({ before: "Ana Souza, Bia Lima", after: "Ana Souza (principal), Bia Lima" });
    });
  });

  it("responsáveis mostram o principal, que vem primeiro", () => {
    expect(
      describeHistoryChange(references("managers", [ANA], [BIA, ANA]), PROPERTY),
    ).toMatchObject({
      label: "Responsáveis",
      before: "Ana Souza (principal)",
      after: "Bia Lima (principal), Ana Souza",
    });
    expect(describeHistoryChange(references("managers", [], [ANA]), PROPERTY).before).toBe(
      "(vazio)",
    );
  });

  it("listas iguais: só o principal foi definido, e antes não havia (D15)", () => {
    expect(
      describeHistoryChange(references("managers", [ANA, BIA], [ANA, BIA]), PROPERTY_SECTOR),
    ).toMatchObject({ before: "Ana Souza, Bia Lima", after: "Ana Souza (principal), Bia Lima" });
  });

  it("no setor, encerrar o principal deixa os demais sem principal (RN-ORG-47)", () => {
    const ended = references("managers", [ROBERTO, ANA, BIA], [ANA, BIA]);

    expect(describeHistoryChange(ended, PROPERTY_SECTOR, "userInactivated").after).toBe(
      "Ana Souza, Bia Lima",
    );
    expect(describeHistoryChange(ended, PROPERTY_SECTOR).after).toBe(
      "Ana Souza (principal), Bia Lima",
    );
  });

  it("no setor, encerrar o principal promove quem restou sozinho (RN-ORG-44)", () => {
    expect(
      describeHistoryChange(
        references("managers", [ROBERTO, ANA], [ANA]),
        PROPERTY_SECTOR,
        "userTransferred",
      ).after,
    ).toBe("Ana Souza (principal)");
  });

  it("a foto e o campo desconhecido vêm sem valores nem códigos", () => {
    expect(describeHistoryChange(change("photoFileId", "file-1", "file-2"), PROPERTY)).toEqual({
      field: "photoFileId",
      label: "Foto",
    });
    expect(describeHistoryChange(change("costCenter", "1", "2"), PROPERTY)).toEqual({
      field: "costCenter",
      label: "Outro dado",
    });
  });
});

describe("groupHistoryByDay", () => {
  const now = new Date(2026, 11, 14, 18, 0);

  it("agrupa por dia no fuso do aparelho, na ordem recebida", () => {
    const at = (day, hour, id) =>
      entry({ id, occurredAt: new Date(2026, 11, day, hour).toISOString() });
    const groups = groupHistoryByDay(
      [at(14, 15, "a"), at(14, 0, "b"), at(13, 23, "c"), at(10, 9, "d")],
      now,
    );

    expect(groups.map(({ label, entries }) => [label, entries.map(({ id }) => id)])).toEqual([
      ["Hoje", ["a", "b"]],
      ["Ontem", ["c"]],
      ["10/12/2026", ["d"]],
    ]);
  });

  it("resume o que foi carregado", () => {
    expect(formatHistorySummary(6, 14)).toBe("Mostrando 6 de 14 eventos");
    expect(formatHistorySummary(1, 1)).toBe("Mostrando 1 de 1 evento");
  });
});

describe("filtros: opções e textos", () => {
  it("cada histórico tem as opções do seu frame", () => {
    const labels = (subject) => getHistoryActionOptions(subject).map(({ label }) => label);

    expect(labels(PROPERTY)).toEqual([
      "Cadastro",
      "Edição",
      "Setores",
      "Responsáveis",
      "Inativação",
      "Reativação",
    ]);
    expect(labels(SECTOR)).toEqual(["Cadastro", "Edição", "Vínculos", "Inativação", "Reativação"]);
    expect(labels(JOB_TITLE)).toEqual([
      "Cadastro",
      "Edição",
      "Cargo superior",
      "Inativação",
      "Reativação",
    ]);
    // Sem "Entradas e saídas" (FR-013).
    expect(labels(PROPERTY_SECTOR)).toEqual(["Responsáveis", "Cargos do setor"]);
  });

  it("no cargo, \"Cargo superior\" filtra a ação Vínculos (cenário 2.2)", () => {
    const { action } = getHistoryActionOptions(JOB_TITLE).find(
      ({ label }) => label === "Cargo superior",
    );

    expect(action).toBe("linksChanged");
    expect(toHistoryQuery(toggleAction(EMPTY_HISTORY_FILTERS, action)).actions).toEqual([
      "linksChanged",
    ]);
  });

  it("o setor na propriedade abre nos últimos 30 dias; os demais, em todo o período", () => {
    expect(getDefaultHistoryFilters(PROPERTY_SECTOR).period).toBe(HISTORY_PERIODS.LAST_30);
    expect(getDefaultHistoryFilters(PROPERTY).period).toBe(HISTORY_PERIODS.ALL);
    expect(hasActiveFilters(getDefaultHistoryFilters(PROPERTY_SECTOR))).toBe(true);
    expect(hasActiveFilters(EMPTY_HISTORY_FILTERS)).toBe(false);
  });

  it("marca e desmarca período e tipos", () => {
    const week = togglePeriod(EMPTY_HISTORY_FILTERS, HISTORY_PERIODS.LAST_7);
    expect(week.period).toBe("7");
    expect(togglePeriod(week, HISTORY_PERIODS.LAST_7).period).toBe("");

    const both = toggleAction(toggleAction(week, "created"), "updated");
    expect(both.actions).toEqual(["created", "updated"]);
    expect(formatFiltersLabel(both)).toBe("Filtros (2)");
    expect(formatClearLabel(both)).toBe("Limpar (2)");
    expect(toggleAction(both, "created").actions).toEqual(["updated"]);
    expect(formatFiltersLabel(week)).toBe("Filtros");
    expect(isSameFilters(both, { ...both, actions: ["updated", "created"] })).toBe(true);
    expect(isSameFilters(both, week)).toBe(false);
  });

  it("descreve o período e o botão de aplicar", () => {
    const custom = { ...EMPTY_HISTORY_FILTERS, period: HISTORY_PERIODS.CUSTOM };

    expect(describePeriod(EMPTY_HISTORY_FILTERS)).toBe("Todo o período");
    expect(describePeriod({ ...EMPTY_HISTORY_FILTERS, period: "90" })).toBe("90 dias");
    expect(describePeriod({ ...custom, from: "01/10/2026", to: "12/10/2026" })).toBe(
      "01/10/2026 a 12/10/2026",
    );
    expect(describePeriod({ ...custom, from: "01/10/2026" })).toBe("Desde 01/10/2026");
    expect(describePeriod({ ...custom, to: "12/10/2026" })).toBe("Até 12/10/2026");
    expect([formatApplyLabel(2), formatApplyLabel(1), formatApplyLabel(null)]).toEqual([
      "Ver 2 eventos",
      "Ver 1 evento",
      "Ver eventos",
    ]);
  });
});

describe("filtros: período", () => {
  const custom = (from, to) => ({
    ...EMPTY_HISTORY_FILTERS,
    period: HISTORY_PERIODS.CUSTOM,
    from,
    to,
  });

  it("o dia final entra inteiro, até o último instante", () => {
    const query = toHistoryQuery(custom("01/10/2026", "12/10/2026"));

    expect(query.occurredFrom).toBe(new Date(2026, 9, 1).toISOString());
    expect(query.occurredTo).toBe(new Date(2026, 9, 12, 23, 59, 59, 999).toISOString());
  });

  it("o mesmo dia nas duas pontas é válido, e cada ponta pode ir sozinha", () => {
    expect(hasPeriodError(custom("12/10/2026", "12/10/2026"))).toBe(false);
    expect(toHistoryQuery(custom("12/10/2026", ""))).toMatchObject({
      occurredFrom: new Date(2026, 9, 12).toISOString(),
      occurredTo: undefined,
    });
    expect(toHistoryQuery(custom("", "12/10/2026")).occurredFrom).toBeUndefined();
  });

  it("a data final antes da inicial é inválida (HIST 12.17)", () => {
    expect(findPeriodErrors(custom("20/10/2026", "12/10/2026"))).toEqual({
      order: PERIOD_ORDER_ERROR,
    });
    expect(hasPeriodError(custom("20/10/2026", "12/10/2026"))).toBe(true);
  });

  it("a data incompleta ou inexistente é inválida no próprio campo", () => {
    expect(findPeriodErrors(custom("31/02/2026", "12/10"))).toEqual({
      from: "Informe a data no formato dd/mm/aaaa.",
      to: "Informe a data no formato dd/mm/aaaa.",
    });
  });

  it("os últimos N dias começam no início do dia, e o personalizado vazio é todo o período", () => {
    const now = new Date(2026, 11, 14, 18, 0);

    expect(toHistoryQuery({ ...EMPTY_HISTORY_FILTERS, period: "7" }, now)).toEqual({
      occurredFrom: new Date(2026, 11, 7).toISOString(),
      occurredTo: undefined,
      actions: [],
    });
    expect(normalizeFilters(custom("", "")).period).toBe(HISTORY_PERIODS.ALL);
    expect(normalizeFilters(custom("01/10/2026", "")).period).toBe(HISTORY_PERIODS.CUSTOM);
  });
});
