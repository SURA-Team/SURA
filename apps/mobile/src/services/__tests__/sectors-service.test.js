// Mock de setores conforme o contrato `estrutura-organizacional.openapi.yaml`
// (TASK-ORG-006): presença como lista (ADR-017), relatório como o próprio CSV
// (ADR-018) e setores do tipo com lista completa e `ETag` (ADR-017).
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const {
  SECTOR_PRESENCE,
  SECTOR_PRESENCE_METRICS,
  createSector,
  exportSectorsReport,
  getPropertyTypeSectors,
  getSectorPresenceRanking,
  listSectors,
  replacePropertyTypeSectors,
} = require("../sectors/sectors-service");
const { getProperty } = require("../properties/properties-service");
const {
  MOCK_SECTORS,
  SECTORS_PAGE_SIZE,
  setMockUsersServiceAvailable,
} = require("../mocks/fixtures/sectors-fixtures");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");
const {
  resetPropertyTypeSectors,
} = require("../mocks/property-type-sectors-store");
const { resetSectors } = require("../mocks/sectors-store");
const { ROLES } = require("../permissions/roles");
const { Buffer } = require("buffer");

const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };

const ACTIVE_SECTORS = MOCK_SECTORS.filter((sector) => sector.status === "active");

afterEach(() => {
  resetSectors();
  resetPropertyTypeSectors();
  setMockUsersServiceAvailable(true);
});

/** Decodifica os bytes do CSV, sem descartar o BOM. */
function decodeUtf8(bytes) {
  return Buffer.from(bytes).toString("utf8");
}

describe("listSectors", () => {
  it("pagina os ativos no formato `Sector`, com `presence` em lista", async () => {
    const response = await listSectors();

    expect(response.items).toHaveLength(SECTORS_PAGE_SIZE);
    expect(response.pagination).toEqual({
      page: 1,
      pageSize: SECTORS_PAGE_SIZE,
      totalItems: ACTIVE_SECTORS.length,
      totalPages: Math.ceil(ACTIVE_SECTORS.length / SECTORS_PAGE_SIZE),
    });
    expect(response.items[0]).toEqual({
      id: expect.any(String),
      code: expect.stringMatching(/^SET-\d{4}$/),
      name: expect.any(String),
      type: expect.any(String),
      presence: expect.any(Array),
      propertiesCount: expect.any(Number),
      collaboratorsCount: expect.any(Number),
      status: "active",
    });
  });

  it("ordena por nome, como o padrão do contrato", async () => {
    const { items } = await listSectors({ pageSize: 100 });
    const names = items.map((sector) => sector.name);

    expect(names).toEqual(
      [...names].sort((a, b) => a.localeCompare(b, "pt-BR", { sensitivity: "base" })),
    );
  });

  it("ordena pela data de cadastro com `sortBy: createdAt` (AJUSTE-034)", async () => {
    const created = await createSector({ name: "Spa", type: "operational" }, HR);
    const idsIn = async (sortOrder) =>
      (await listSectors({ pageSize: 100, sortBy: "createdAt", sortOrder })).items.map(
        (item) => item.id,
      );
    const newestFirst = await idsIn("desc");

    expect(newestFirst[0]).toBe(created.id);
    expect(await idsIn("asc")).toEqual([...newestFirst].reverse());
  });

  it("só devolve os inativos com `status: inactive` (RN-ORG-167)", async () => {
    const { items } = await listSectors({ pageSize: 100, filters: { status: "inactive" } });

    expect(items.map((sector) => sector.name)).toEqual(["Marketing"]);
  });

  it("leva uma página fora do intervalo para a última", async () => {
    const response = await listSectors({ page: 99 });

    expect(response.pagination.page).toBe(response.pagination.totalPages);
    expect(response.items.length).toBeGreaterThan(0);
  });

  it("busca pelo nome ignorando caixa e acento", async () => {
    const response = await listSectors({ search: "RECEPCAO" });

    expect(response.items.map((sector) => sector.name)).toEqual(["Recepção"]);
  });

  it("filtra por presença contida na lista e por tipo ao mesmo tempo", async () => {
    const response = await listSectors({
      filters: { presence: SECTOR_PRESENCE.HEADQUARTERS, type: "support" },
      pageSize: 50,
    });

    expect(response.items.map((sector) => sector.name).sort()).toEqual(
      ["Manutenção", "Operações", "Tecnologia"].sort(),
    );
    response.items.forEach((sector) => {
      expect(sector.presence).toContain(SECTOR_PRESENCE.HEADQUARTERS);
    });
  });

  it("responde vazio, e não com erro, quando nada casa", async () => {
    const response = await listSectors({ search: "inexistente" });

    expect(response.items).toEqual([]);
    expect(response.pagination).toMatchObject({ totalItems: 0, totalPages: 1 });
  });
});

describe("presença derivada dos tipos de propriedade (ADR-017)", () => {
  async function sectorNamed(name) {
    const { items } = await listSectors({ search: name, filters: {} });
    return items.find((sector) => sector.name === name);
  }

  it("lista os dois tipos quando o setor existe em hotéis e em sedes", async () => {
    const sector = await sectorNamed("Manutenção");

    expect(sector.presence).toEqual(["hotels", "headquarters"]);
    // 30 propriedades no mock, 5 delas inativas.
    expect(sector.propertiesCount).toBe(25);
  });

  it("não conta as propriedades inativas, como o org-api", async () => {
    // Recepção só existe em hotéis: 24 no mock, 5 deles inativos.
    const sector = await sectorNamed("Recepção");

    expect(sector.presence).toEqual(["hotels"]);
    expect(sector.propertiesCount).toBe(19);
  });

  it("tem lista vazia, e não `null`, quando o setor não tem vínculo", async () => {
    const sector = await sectorNamed("Qualidade");

    expect(sector.presence).toEqual([]);
    expect(sector.propertiesCount).toBe(0);
  });

  it("conta e localiza cada setor pelas propriedades que o listam", async () => {
    const { items } = await listSectors({ pageSize: 100 });

    items.forEach((sector) => {
      const properties = MOCK_PROPERTIES.filter((property) =>
        property.sectors.some((item) => item.id === sector.id),
      );
      const presence = ["hotel", "headquarters"]
        .filter((type) => properties.some((property) => property.type === type))
        .map((type) => (type === "hotel" ? "hotels" : "headquarters"));
      const activeProperties = properties.filter((property) => property.status !== "inactive");

      expect(sector.propertiesCount).toBe(activeProperties.length);
      expect(sector.presence).toEqual(presence);
    });
  });

  it("todo setor listado numa propriedade existe na listagem de setores", () => {
    // `SectorRef` do contrato: o id e o nome batem com o setor da listagem.
    const sectorsById = new Map(MOCK_SECTORS.map((sector) => [sector.id, sector]));

    MOCK_PROPERTIES.flatMap((property) => property.sectors).forEach((ref) => {
      expect(sectorsById.get(ref.id)?.name).toBe(ref.name);
    });
  });
});

describe("proporção de colaboradores", () => {
  it("segue a rede: ~1600 nos hotéis, ~200 nas sedes e poucos no apoio", async () => {
    const { items } = await listSectors({ pageSize: 100 });
    const sum = (predicate) =>
      items.filter(predicate).reduce((total, sector) => total + sector.collaboratorsCount, 0);

    expect(
      sum((sector) => sector.presence.includes("hotels") && sector.type !== "support"),
    ).toBe(1600);
    expect(
      sum((sector) => sector.presence.includes("headquarters") && sector.type !== "support"),
    ).toBe(200);
    expect(sum((sector) => sector.type === "support")).toBeLessThan(100);
  });
});

describe("getSectorPresenceRanking", () => {
  it("traz todos os setores ativos, do maior para o menor", async () => {
    const ranking = await getSectorPresenceRanking();

    expect(ranking.metric).toBe(SECTOR_PRESENCE_METRICS.PROPERTIES);
    expect(ranking.max).toBe(25);
    expect(ranking.items).toHaveLength(ACTIVE_SECTORS.length);
    expect(ranking.items[0]).toMatchObject({
      name: "Manutenção",
      presence: ["hotels", "headquarters"],
    });
    expect(ranking.items.some((item) => item.presence.length === 0)).toBe(true);

    const values = ranking.items.map((item) => item.value);
    expect(values).toEqual([...values].sort((a, b) => b - a));
  });

  it("respeita o limite quando pedido", async () => {
    const ranking = await getSectorPresenceRanking({ limit: 3 });

    expect(ranking.items.map((item) => item.name)).toEqual([
      "Manutenção",
      "Recepção",
      "Governança",
    ]);
  });

  it("conta colaboradores quando pedido", async () => {
    const ranking = await getSectorPresenceRanking({
      metric: SECTOR_PRESENCE_METRICS.COLLABORATORS,
      limit: 3,
    });

    expect(ranking.metric).toBe(SECTOR_PRESENCE_METRICS.COLLABORATORS);
    expect(ranking.items.map((item) => item.name)).toEqual([
      "Recepção",
      "Copa",
      "Governança",
    ]);
  });

  it("deixa os setores inativos de fora", async () => {
    const ranking = await getSectorPresenceRanking({ limit: 100 });
    const inactive = MOCK_SECTORS.filter((sector) => sector.status !== "active");

    expect(inactive.length).toBeGreaterThan(0);
    inactive.forEach((sector) => {
      expect(ranking.items.some((item) => item.id === sector.id)).toBe(false);
    });
  });

  it("cai em propriedades quando a métrica é desconhecida", async () => {
    const ranking = await getSectorPresenceRanking({ metric: "outra" });

    expect(ranking.metric).toBe(SECTOR_PRESENCE_METRICS.PROPERTIES);
  });
});

describe("exportSectorsReport (ADR-018)", () => {
  it("devolve o próprio arquivo, em UTF-8 com BOM", async () => {
    const report = await exportSectorsReport();

    expect(report.fileName).toMatch(/^relatorio-setores-\d{4}-\d{2}-\d{2}\.csv$/);
    expect(report.contentType).toBe("text/csv; charset=utf-8");
    expect(report.bytes).toBeInstanceOf(Uint8Array);
    expect([...report.bytes.slice(0, 3)]).toEqual([0xef, 0xbb, 0xbf]);
  });

  it("usa `;`, cabeçalhos e valores em português e uma linha por setor", async () => {
    const report = await exportSectorsReport();
    const lines = decodeUtf8(report.bytes).replace(/^﻿/, "").trimEnd().split("\r\n");

    expect(lines[0]).toBe("Setor;Tipo;Presença;Propriedades;Colaboradores;Status");
    // Sem `status`, os inativos não vão, como na listagem.
    expect(lines).toHaveLength(ACTIVE_SECTORS.length + 1);
    expect(lines).toContain("Manutenção;Suporte;Hotéis, Sedes;25;18;Ativo");
    expect(lines).toContain("Qualidade;Administrativo;;0;0;Ativo");
  });

  it("respeita a busca e os filtros da tela", async () => {
    const report = await exportSectorsReport({
      search: "",
      filters: { status: "inactive" },
    });
    const text = decodeUtf8(report.bytes);

    expect(text).toContain("Marketing;Administrativo;;0;0;Inativo");
    expect(text).not.toContain("Recepção");
  });

  it("falha como o servidor com a busca reservada `erro`", async () => {
    await expect(exportSectorsReport({ search: "erro" })).rejects.toMatchObject({
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  });
});

describe("setores do tipo de propriedade (ADR-017)", () => {
  it("lê a lista do tipo, no formato `SectorRef`, com o `ETag`", async () => {
    const result = await getPropertyTypeSectors("hotel");

    expect(result.type).toBe("hotel");
    expect(result.etag).toEqual(expect.any(String));
    expect(result.sectors).toContainEqual({ id: "sector-recepcao", name: "Recepção" });
  });

  it("recusa tipo fora de `PropertyType` com 400", async () => {
    await expect(getPropertyTypeSectors("hostel")).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "type" },
    });
  });

  it("substitui a lista completa, trata repetidos como conjunto e muda o ETag", async () => {
    const { etag, sectors } = await getPropertyTypeSectors("hotel");
    const sectorIds = [...sectors.map((sector) => sector.id), "sector-qualidade"];

    const result = await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...sectorIds, "sector-qualidade"] },
      { etag, roles: HR.roles },
    );

    expect(result.sectors.map((sector) => sector.id)).toEqual(sectorIds);
    expect(result.etag).not.toBe(etag);
  });

  it("reflete a substituição na presença do setor e nas propriedades do tipo", async () => {
    const { etag, sectors } = await getPropertyTypeSectors("hotel");
    await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...sectors.map((sector) => sector.id), "sector-qualidade"] },
      { etag, roles: HR.roles },
    );

    const { items } = await listSectors({ search: "Qualidade" });
    const hotel = MOCK_PROPERTIES.find((property) => property.type === "hotel");
    const { property } = await getProperty(hotel.id);

    expect(items[0].presence).toEqual(["hotels"]);
    expect(property.sectors).toContainEqual({ id: "sector-qualidade", name: "Qualidade" });
  });

  it("retira um setor sem colaboradores", async () => {
    const first = await getPropertyTypeSectors("hotel");
    const added = await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...first.sectors.map((sector) => sector.id), "sector-qualidade"] },
      { etag: first.etag, roles: HR.roles },
    );

    const removed = await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: first.sectors.map((sector) => sector.id) },
      { etag: added.etag, roles: HR.roles },
    );

    expect(removed.sectors).toEqual(first.sectors);
  });

  it("recusa com 409 a retirada de setor com colaboradores, sem aplicar nada", async () => {
    const { etag, sectors } = await getPropertyTypeSectors("hotel");
    const withoutReception = sectors
      .map((sector) => sector.id)
      .filter((id) => id !== "sector-recepcao");

    const error = await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: withoutReception },
      { etag, roles: HR.roles },
    ).catch((caught) => caught);

    expect(error).toMatchObject({ status: 409, code: "SECTOR_HAS_LINKED_USERS" });
    expect(error.details.sectors).toEqual([
      expect.objectContaining({
        id: "sector-recepcao",
        name: "Recepção",
        properties: expect.arrayContaining([
          expect.objectContaining({
            id: expect.any(String),
            name: expect.any(String),
            linkedUsersCount: expect.any(Number),
            effects: { pendingInvitationsCount: expect.any(Number) },
          }),
        ]),
      }),
    ]);
    // O total dos convites que seriam cancelados, à parte (TASK-DOC-066).
    expect(error.details.effects).toEqual({ pendingInvitationsCount: 3 });
    await expect(getPropertyTypeSectors("hotel")).resolves.toEqual({
      type: "hotel",
      sectors,
      propertiesCount: expect.any(Number),
      etag,
    });
  });

  // SPEC-008 (D8): convites pendentes não impedem a retirada.
  it("grava a retirada de setor só com convites pendentes", async () => {
    const first = await getPropertyTypeSectors("hotel");
    const ids = first.sectors.map((sector) => sector.id);
    const added = await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...ids, "sector-qualidade"] },
      { etag: first.etag, roles: HR.roles },
    );

    // Qualidade tem 2 convites pendentes em Hotéis e nenhum usuário ativo.
    const removed = await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: ids },
      { etag: added.etag, roles: HR.roles },
    );

    expect(removed.sectors.map((sector) => sector.id)).toEqual(ids);
  });

  it("soma no 409 os convites dos setores retirados sem usuários ativos", async () => {
    const first = await getPropertyTypeSectors("hotel");
    const ids = first.sectors.map((sector) => sector.id);
    const added = await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...ids, "sector-qualidade"] },
      { etag: first.etag, roles: HR.roles },
    );

    const error = await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: ids.filter((id) => id !== "sector-recepcao") },
      { etag: added.etag, roles: HR.roles },
    ).catch((caught) => caught);

    expect(error).toMatchObject({ status: 409, code: "SECTOR_HAS_LINKED_USERS" });
    // Só Recepção bloqueia; o total conta os 3 dela e os 2 de Qualidade.
    expect(error.details.sectors.map((sector) => sector.id)).toEqual(["sector-recepcao"]);
    expect(error.details.effects).toEqual({ pendingInvitationsCount: 5 });
    await expect(getPropertyTypeSectors("hotel")).resolves.toMatchObject({ etag: added.etag });
  });

  it("recusa com 503 a retirada com o Serviço de Usuários indisponível, sem aplicar nada", async () => {
    const { etag, sectors } = await getPropertyTypeSectors("headquarters");
    const ids = sectors.map((sector) => sector.id);
    expect(ids).toContain("sector-juridico");

    await expect(
      replacePropertyTypeSectors(
        "headquarters",
        { sectorIds: ids.filter((id) => id !== "sector-juridico") },
        { etag, roles: HR.roles },
      ),
    ).rejects.toMatchObject({ status: 503, code: "SERVICE_UNAVAILABLE" });
    await expect(getPropertyTypeSectors("headquarters")).resolves.toEqual({
      type: "headquarters",
      sectors,
      propertiesCount: expect.any(Number),
      etag,
    });
  });

  it("recusa id inexistente com 400, sem aplicar nada", async () => {
    const { etag, sectors } = await getPropertyTypeSectors("hotel");

    await expect(
      replacePropertyTypeSectors(
        "hotel",
        { sectorIds: [...sectors.map((sector) => sector.id), "sector-inexistente"] },
        { etag, roles: HR.roles },
      ),
    ).rejects.toMatchObject({ status: 400, code: "VALIDATION_ERROR", details: { field: "sectorIds" } });
    await expect(getPropertyTypeSectors("hotel")).resolves.toMatchObject({ etag });
  });

  it("exige `If-Match` (428) e a versão atual (412)", async () => {
    const { etag, sectors } = await getPropertyTypeSectors("hotel");
    const sectorIds = sectors.map((sector) => sector.id);

    await expect(
      replacePropertyTypeSectors("hotel", { sectorIds }, { roles: HR.roles }),
    ).rejects.toMatchObject({ status: 428, code: "PRECONDITION_REQUIRED" });

    // Outra pessoa salva primeiro com o mesmo ETag.
    await replacePropertyTypeSectors("hotel", { sectorIds }, { etag, roles: HR.roles });

    await expect(
      replacePropertyTypeSectors("hotel", { sectorIds }, { etag, roles: HR.roles }),
    ).rejects.toMatchObject({ status: 412, code: "PRECONDITION_FAILED" });
  });

  it("simula outra pessoa salvando antes ao incluir Qualidade em Sede (412)", async () => {
    const { etag, sectors } = await getPropertyTypeSectors("headquarters");
    const sectorIds = [...sectors.map((sector) => sector.id), "sector-qualidade"];

    await expect(
      replacePropertyTypeSectors("headquarters", { sectorIds }, { etag, roles: HR.roles }),
    ).rejects.toMatchObject({ status: 412, code: "PRECONDITION_FAILED" });

    const latest = await getPropertyTypeSectors("headquarters");
    expect(latest.etag).not.toBe(etag);
    expect(latest.sectors).toContainEqual({ id: "sector-qualidade", name: "Qualidade" });

    // Com o ETag novo, a próxima tentativa passa.
    await expect(
      replacePropertyTypeSectors(
        "headquarters",
        { sectorIds },
        { etag: latest.etag, roles: HR.roles },
      ),
    ).resolves.toMatchObject({ type: "headquarters" });
  });

  it("exige a permissão própria da alteração", async () => {
    const { etag, sectors } = await getPropertyTypeSectors("hotel");

    await expect(
      replacePropertyTypeSectors(
        "hotel",
        { sectorIds: sectors.map((sector) => sector.id) },
        { etag, roles: MANAGER.roles },
      ),
    ).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: "structures.propertyTypeSectors.update" },
    });
  });
});

// SPEC-006, D1 e D8; data-model.md, 2.8 Mock.
describe("filtro de situação e Serviço de Usuários fora do ar (mock)", () => {
  const INACTIVE = MOCK_SECTORS.filter((sector) => sector.status === "inactive");

  it("`status=all` devolve ativos e inativos", async () => {
    const { items, pagination } = await listSectors({
      pageSize: 100,
      filters: { status: "all" },
    });

    expect(pagination.totalItems).toBe(MOCK_SECTORS.length);
    expect(new Set(items.map((sector) => sector.status))).toEqual(
      new Set(["active", "inactive"]),
    );
  });

  it.each([
    ["active", () => ACTIVE_SECTORS.length],
    ["inactive", () => INACTIVE.length],
  ])("`status=%s` devolve só essa situação", async (status, expected) => {
    const { items, pagination } = await listSectors({ pageSize: 100, filters: { status } });

    expect(pagination.totalItems).toBe(expected());
    expect(items.every((sector) => sector.status === status)).toBe(true);
  });

  it("com o Serviço de Usuários fora do ar, contagens e ranking de colaboradores nulos", async () => {
    setMockUsersServiceAvailable(false);

    const { items } = await listSectors({ pageSize: 100, filters: { status: "all" } });
    const ranking = await getSectorPresenceRanking({
      metric: SECTOR_PRESENCE_METRICS.COLLABORATORS,
    });

    expect(items.every((sector) => sector.collaboratorsCount === null)).toBe(true);
    expect(ranking.max).toBeNull();
    expect(ranking.items.every((item) => item.value === null)).toBe(true);
    // Sem os números, a lista fica na ordem por nome.
    const names = ranking.items.map((item) => item.name);
    expect(names).toEqual(
      [...names].sort((a, b) => a.localeCompare(b, "pt-BR", { sensitivity: "base" })),
    );
  });
});
