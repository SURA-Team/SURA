// Histórico da estrutura no modo mock (SPEC-012, T035; cenários 2.1, 2.2 e 2.6):
// formato `HistoryEntry` do contrato, ordem, filtros, paginação, erros e CSV.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  HISTORY_ACTIONS,
  HISTORY_FIELD_LABELS,
  HISTORY_ORIGIN_LABELS,
  exportPropertySectorHistory,
  listJobTitleHistory,
  listPropertyHistory,
  listPropertySectorHistory,
  listSectorHistory,
} = require("../history/history-service");
const {
  getPropertySector,
  listPropertySectorCollaborators,
  replacePropertySectorManagers,
} = require("../property-sectors/property-sectors-service");
const { createSector } = require("../sectors/sectors-service");
const { resetHistory } = require("../mocks/history-store");
const { MOCK_JOB_TITLES } = require("../mocks/fixtures/job-titles-fixtures");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");
const { MOCK_SECTORS } = require("../mocks/fixtures/sectors-fixtures");
const { sectorRefsOfType } = require("../mocks/property-type-sectors-store");
const { ROLES } = require("../permissions/roles");

const ADMIN = { roles: [ROLES.ADMIN] };
const ALL = { page: 1, pageSize: 100 };
const property = MOCK_PROPERTIES.find((item) => item.status === "active");
const sector = sectorRefsOfType(property.type)[0];

const LISTS = [
  ["propriedade", (query, context = ADMIN) => listPropertyHistory(property.id, query, context)],
  ["setor", (query, context = ADMIN) => listSectorHistory(MOCK_SECTORS[0].id, query, context)],
  ["cargo", (query, context = ADMIN) => listJobTitleHistory(MOCK_JOB_TITLES[2].id, query, context)],
  [
    "setor na propriedade",
    (query, context = ADMIN) => listPropertySectorHistory(property.id, sector.id, query, context),
  ],
];

beforeEach(() => resetHistory());

describe.each(LISTS)("histórico: %s (mock)", (_name, list) => {
  it("devolve itens no formato `HistoryEntry`, do mais recente ao mais antigo", async () => {
    const { items, pagination } = await list(ALL);

    expect(items.length).toBeGreaterThan(5);
    expect(pagination).toEqual({
      page: 1,
      pageSize: 100,
      totalItems: items.length,
      totalPages: 1,
    });
    expect(new Set(items.map((item) => item.id)).size).toBe(items.length);

    const instants = items.map((item) => Date.parse(item.occurredAt));
    expect(instants).toEqual([...instants].sort((a, b) => b - a));
    expect(instants[0]).toBeLessThanOrEqual(Date.now());

    for (const item of items) {
      const { origin, ...required } = item;
      expect(Object.keys(required).sort()).toEqual(
        ["action", "actor", "changes", "id", "occurredAt", "reason"].sort(),
      );
      expect(Object.values(HISTORY_ACTIONS)).toContain(item.action);
      expect(Object.keys(item.actor).sort()).toEqual(["id", "name"]);
      if (origin !== undefined) expect(Object.keys(HISTORY_ORIGIN_LABELS)).toContain(origin);

      for (const change of item.changes) {
        expect(Object.keys(HISTORY_FIELD_LABELS)).toContain(change.field);
        expect(change).toHaveProperty("previousValue");
        expect(change).toHaveProperty("newValue");
        // Os nomes vêm na mesma ordem dos identificadores.
        if (change.newReferences && Array.isArray(change.newValue)) {
          expect(change.newReferences.map(({ id }) => id)).toEqual(change.newValue);
          expect(change.previousReferences.map(({ id }) => id)).toEqual(change.previousValue);
        }
      }
    }
  });

  it("pagina sem repetir nem perder itens", async () => {
    const everything = await list(ALL);
    const first = await list({ page: 1, pageSize: 3 });
    const second = await list({ page: 2, pageSize: 3 });

    expect([...first.items, ...second.items]).toEqual(everything.items.slice(0, 6));
    expect(first.pagination.totalPages).toBe(Math.ceil(everything.items.length / 3));
  });

  it("filtra por ação, com mais de uma, e por período inclusivo", async () => {
    const { items } = await list(ALL);
    const actions = [items[0].action, items[items.length - 1].action];
    const byAction = await list({ ...ALL, actions });
    expect(byAction.items).toEqual(items.filter((item) => actions.includes(item.action)));

    const occurredFrom = items[3].occurredAt;
    const occurredTo = items[1].occurredAt;
    const byPeriod = await list({ ...ALL, occurredFrom, occurredTo });
    expect(byPeriod.items).toEqual(
      items.filter((item) => item.occurredAt >= occurredFrom && item.occurredAt <= occurredTo),
    );
  });

  it("recusa período invertido e ação desconhecida com `VALIDATION_ERROR`", async () => {
    await expect(
      list({ occurredFrom: "2026-11-02T00:00:00Z", occurredTo: "2026-11-01T00:00:00Z" }),
    ).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "occurredTo" },
    });
    await expect(list({ actions: ["deleted"] })).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "action" },
    });
  });

  it("sem `structures.history.read`, responde 403 com a permissão exigida", async () => {
    // O RH não recebe a permissão (ADR-035).
    await expect(list(ALL, { roles: [ROLES.HR] })).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: "structures.history.read" },
    });
  });

  it("consultar não cria item (RN-ORG-153)", async () => {
    const before = await list(ALL);
    const after = await list(ALL);

    expect(after).toEqual(before);
  });
});

describe("histórico (mock): registros", () => {
  it("responde 404 com o código de cada registro", async () => {
    await expect(listPropertyHistory("nao-existe", ALL, ADMIN)).rejects.toMatchObject({
      status: 404,
      code: "PROPERTY_NOT_FOUND",
    });
    await expect(listSectorHistory("nao-existe", ALL, ADMIN)).rejects.toMatchObject({
      status: 404,
      code: "SECTOR_NOT_FOUND",
    });
    await expect(listJobTitleHistory("nao-existe", ALL, ADMIN)).rejects.toMatchObject({
      status: 404,
      code: "JOB_TITLE_NOT_FOUND",
    });
    await expect(
      listPropertySectorHistory(property.id, "nao-existe", ALL, ADMIN),
    ).rejects.toMatchObject({ status: 404, code: "SECTOR_NOT_FOUND" });
    await expect(
      listPropertySectorHistory("nao-existe", sector.id, ALL, ADMIN),
    ).rejects.toMatchObject({ status: 404, code: "PROPERTY_NOT_FOUND" });
  });

  it("registro inativo tem histórico, com a inativação no topo", async () => {
    const inactive = MOCK_PROPERTIES.find((item) => item.status === "inactive");
    const { items } = await listPropertyHistory(inactive.id, ALL, ADMIN);

    expect(items[0]).toMatchObject({ action: "inactivated", changes: [] });
    expect(items[1]).toMatchObject({ action: "managersChanged", origin: "propertyInactivated" });
  });

  it("registro criado na execução tem só o item do cadastro", async () => {
    const created = await createSector({ name: "Spa", type: "support" }, ADMIN);
    const { items } = await listSectorHistory(created.id, ALL, ADMIN);

    expect(items).toEqual([
      expect.objectContaining({ action: "created", changes: [], reason: null }),
    ]);
  });

  it("traz item com nome de quem fez e de referência `null` (FR-014)", async () => {
    const { items } = await listPropertyHistory(property.id, ALL, ADMIN);

    expect(items.some((item) => item.actor.name === null)).toBe(true);
    expect(
      items.some((item) =>
        item.changes.some((change) => change.previousReferences?.some(({ name }) => name === null)),
      ),
    ).toBe(true);
  });
});

describe("histórico do setor na propriedade (mock)", () => {
  it("junta os itens do setor e as trocas de responsáveis, sem colaboradores", async () => {
    const pair = await listPropertySectorHistory(property.id, sector.id, ALL, ADMIN);
    const own = await listSectorHistory(sector.id, ALL, ADMIN);
    const ids = pair.items.map((item) => item.id);

    for (const item of own.items) expect(ids).toContain(item.id);
    expect(pair.items.some((item) => item.action === "managersChanged")).toBe(true);
    expect(own.items.some((item) => item.action === "managersChanged")).toBe(false);
  });

  it("a troca dos responsáveis acrescenta um item, com os nomes e o principal primeiro", async () => {
    const before = await listPropertySectorHistory(property.id, sector.id, ALL, ADMIN);
    const { etag } = await getPropertySector(property.id, sector.id);
    const { items: team } = await listPropertySectorCollaborators(property.id, sector.id, ALL);
    const [first, second] = team;

    await replacePropertySectorManagers(
      property.id,
      sector.id,
      {
        managers: [
          { userId: first.id, primary: false },
          { userId: second.id, primary: true },
        ],
      },
      { etag, roles: ADMIN.roles },
    );

    const after = await listPropertySectorHistory(property.id, sector.id, ALL, ADMIN);
    expect(after.pagination.totalItems).toBe(before.pagination.totalItems + 1);
    expect(after.items[0]).toMatchObject({
      action: "managersChanged",
      changes: [
        {
          field: "managers",
          newValue: [second.id, first.id],
          newReferences: [
            { id: second.id, name: second.name },
            { id: first.id, name: first.name },
          ],
        },
      ],
      reason: null,
    });
  });

  it("exporta o CSV do ADR-018 com os mesmos filtros e sem paginação", async () => {
    const actions = ["managersChanged"];
    const { items } = await listPropertySectorHistory(
      property.id,
      sector.id,
      { ...ALL, actions },
      ADMIN,
    );
    const file = await exportPropertySectorHistory(property.id, sector.id, { actions }, ADMIN);
    const text = new TextDecoder("utf-8", { ignoreBOM: true }).decode(file.bytes);
    const [header, ...rows] = text.trimEnd().split("\r\n");

    expect([...file.bytes.slice(0, 3)]).toEqual([0xef, 0xbb, 0xbf]);
    expect(header.slice(1)).toBe(
      "Data e hora;Ação;Quem alterou;Campo;Valor anterior;Novo valor;Motivo",
    );
    expect(rows).toHaveLength(items.length);
    for (const row of rows) {
      expect(row).toMatch(/^\d{2}\/\d{2}\/\d{4} \d{2}:\d{2};Troca de responsáveis;[^;]+;Responsáveis;/);
    }
    expect(file.contentType).toBe("text/csv; charset=utf-8");
    expect(file.fileName).toMatch(/^historico-setor-[a-z0-9-]+-\d{4}-\d{2}-\d{2}\.csv$/);
  });

  it("no CSV, o item sem campos ocupa uma linha e nenhum código aparece", async () => {
    const file = await exportPropertySectorHistory(property.id, sector.id, {}, ADMIN);
    const text = new TextDecoder().decode(file.bytes);

    expect(text).toMatch(/;Cadastro;[^;]+;;;;\r\n/);
    expect(text).not.toMatch(/manager-|job-title-|headquarters|managersChanged|operational/);
  });

  it("a exportação recusa quem não tem a permissão e o período invertido", async () => {
    await expect(
      exportPropertySectorHistory(property.id, sector.id, {}, { roles: [ROLES.MANAGER] }),
    ).rejects.toMatchObject({ status: 403, code: "FORBIDDEN" });
    await expect(
      exportPropertySectorHistory(
        property.id,
        sector.id,
        { occurredFrom: "2026-11-02T00:00:00Z", occurredTo: "2026-11-01T00:00:00Z" },
        ADMIN,
      ),
    ).rejects.toMatchObject({ status: 400, details: { field: "occurredTo" } });
  });
});
