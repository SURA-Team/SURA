// Setor na propriedade no modo mock (SPEC-009, pesquisa D9; PROP 05 e 05.1),
// no formato do contrato `estrutura-organizacional.openapi.yaml`. O histórico
// (PROP 05.2) continua só no mock, até a SPEC-012 (DEC-020).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  exportPropertySectorHistory,
  getPropertySector,
  getPropertySectorManagers,
  isPropertySectorHistoryAvailable,
  listPropertySectorCollaborators,
  listPropertySectorHistory,
  replacePropertySectorManagers,
} = require("../property-sectors/property-sectors-service");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");
const { sectorRefsOfType } = require("../mocks/property-type-sectors-store");
const { ROLES } = require("../permissions/roles");

const HR = [ROLES.HR];
const MANAGER = [ROLES.MANAGER];
const property = MOCK_PROPERTIES.find((item) => item.status !== "inactive");
const inactiveProperty = MOCK_PROPERTIES.find((item) => item.status === "inactive");
const sectors = sectorRefsOfType(property.type);

// O estado do mock vale para a execução inteira: cada teste usa o próprio setor.
function sectorAt(index) {
  return sectors[index % sectors.length].id;
}

async function teamOf(propertyId, sectorId) {
  const { items } = await listPropertySectorCollaborators(propertyId, sectorId, {
    page: 1,
    pageSize: 50,
  });
  return items;
}

describe("detalhe do setor na propriedade (mock)", () => {
  it("devolve o PropertySectorDetail do contrato, com o ETag da lista de responsáveis", async () => {
    const data = await getPropertySector(property.id, sectorAt(0));

    expect(data).toMatchObject({
      propertyId: property.id,
      sector: { id: sectorAt(0), name: sectors[0].name },
      link: { status: "withCollaborators", propertyType: property.type },
      reference: { source: "sector" },
      etag: '"v1"',
    });
    expect(data.sector).toEqual(
      expect.objectContaining({ code: expect.any(String), type: expect.any(String) }),
    );
    expect(data.managers).toEqual([expect.objectContaining({ primary: true })]);
    expect(typeof data.collaboratorsCount).toBe("number");
    expect(Array.isArray(data.jobTitles)).toBe(true);
    // Sem "Inativar" nem "Exportar dados" (DOC-068, q11 e q15).
    expect(data).not.toHaveProperty("collaborators");
    expect(data).not.toHaveProperty("recentHistory");
  });

  it("recusa setor que não é do tipo da propriedade e propriedade inexistente", async () => {
    await expect(getPropertySector(property.id, "sector-inexistente")).rejects.toMatchObject({
      status: 404,
      code: "SECTOR_NOT_FOUND",
    });
    await expect(getPropertySector("property-inexistente", sectorAt(0))).rejects.toMatchObject({
      status: 404,
      code: "PROPERTY_NOT_FOUND",
    });
  });

  it("lê os responsáveis com o mesmo ETag do detalhe", async () => {
    const detail = await getPropertySector(property.id, sectorAt(0));
    const managers = await getPropertySectorManagers(property.id, sectorAt(0));

    expect(managers).toMatchObject({
      propertyId: property.id,
      sectorId: sectorAt(0),
      managers: detail.managers,
      reference: detail.reference,
      etag: detail.etag,
    });
  });
});

describe("colaboradores do setor na propriedade (mock)", () => {
  it("pagina com o total igual à contagem do detalhe (FR-002)", async () => {
    const detail = await getPropertySector(property.id, sectorAt(1));
    const first = await listPropertySectorCollaborators(property.id, sectorAt(1), {
      page: 1,
      pageSize: 2,
    });

    expect(first.pagination.totalItems).toBe(detail.collaboratorsCount);
    expect(first.items.length).toBeLessThanOrEqual(2);
    expect(first.items[0]).toEqual(
      expect.objectContaining({
        id: expect.any(String),
        name: expect.any(String),
        sector: { id: sectorAt(1), name: sectors[1 % sectors.length].name },
        jobTitle: expect.objectContaining({ name: expect.any(String) }),
      }),
    );
  });

  it("busca pelo nome sem diferenciar maiúsculas e acentos", async () => {
    const [person] = await teamOf(property.id, sectorAt(1));
    const term = person.name.split(" ")[0].toUpperCase();

    const { items } = await listPropertySectorCollaborators(property.id, sectorAt(1), {
      search: term,
    });

    expect(items.map((item) => item.id)).toContain(person.id);
  });
});

describe("troca dos responsáveis do setor na propriedade (mock)", () => {
  it("substitui a lista com If-Match e devolve o novo ETag", async () => {
    const sectorId = sectorAt(2);
    const { etag } = await getPropertySectorManagers(property.id, sectorId);
    const team = await teamOf(property.id, sectorId);
    const next = team[team.length - 1];

    const result = await replacePropertySectorManagers(
      property.id,
      sectorId,
      { managers: [{ userId: next.id, primary: false }] },
      { etag, roles: HR },
    );

    // Um único item vira o principal (RN-ORG-44).
    expect(result.managers).toEqual([expect.objectContaining({ id: next.id, primary: true })]);
    expect(result.etag).not.toBe(etag);
  });

  it("sem mudança, não gera nova versão", async () => {
    const sectorId = sectorAt(3);
    const current = await getPropertySectorManagers(property.id, sectorId);

    const result = await replacePropertySectorManagers(
      property.id,
      sectorId,
      { managers: current.managers.map((manager) => ({ userId: manager.id, primary: manager.primary })) },
      { etag: current.etag, roles: HR },
    );

    expect(result.etag).toBe(current.etag);
  });

  it("com a lista vazia, vale o responsável da propriedade (RN-ORG-46)", async () => {
    const sectorId = sectorAt(4);
    const { etag } = await getPropertySectorManagers(property.id, sectorId);

    const result = await replacePropertySectorManagers(
      property.id,
      sectorId,
      { managers: [] },
      { etag, roles: HR },
    );

    expect(result.managers).toEqual([]);
    expect(result.reference.source).toBe("property");
  });

  it("recusa sem If-Match (428) e com a versão antiga (412)", async () => {
    const sectorId = sectorAt(5);
    const { etag } = await getPropertySectorManagers(property.id, sectorId);

    await expect(
      replacePropertySectorManagers(property.id, sectorId, { managers: [] }, { roles: HR }),
    ).rejects.toMatchObject({ status: 428, code: "PRECONDITION_REQUIRED" });

    await replacePropertySectorManagers(property.id, sectorId, { managers: [] }, { etag, roles: HR });
    const team = await teamOf(property.id, sectorId);
    await expect(
      replacePropertySectorManagers(
        property.id,
        sectorId,
        { managers: [{ userId: team[0].id, primary: true }] },
        { etag, roles: HR },
      ),
    ).rejects.toMatchObject({ status: 412, code: "PRECONDITION_FAILED" });
  });

  it("recusa a lista inválida com details.field (ADR-011)", async () => {
    const sectorId = sectorAt(6);
    const { etag } = await getPropertySectorManagers(property.id, sectorId);
    const team = await teamOf(property.id, sectorId);
    const replace = (managers) =>
      replacePropertySectorManagers(property.id, sectorId, { managers }, { etag, roles: HR });

    await expect(replace([{ userId: "fora-do-setor", primary: true }])).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "managers[0].userId" },
    });
    await expect(
      replace([
        { userId: team[0].id, primary: true },
        { userId: team[0].id, primary: false },
      ]),
    ).rejects.toMatchObject({ details: { field: "managers[1].userId" } });
    if (team.length >= 2) {
      await expect(
        replace([
          { userId: team[0].id, primary: false },
          { userId: team[1].id, primary: false },
        ]),
      ).rejects.toMatchObject({ details: { field: "managers" } });
    }
    await expect(
      replace(Array.from({ length: 6 }, (_, index) => ({ userId: `u-${index}`, primary: index === 0 }))),
    ).rejects.toMatchObject({ details: { field: "managers" } });
  });

  it("recusa quem não pode trocar os responsáveis (403) e a propriedade inativa (409)", async () => {
    const sectorId = sectorAt(7);
    const { etag } = await getPropertySectorManagers(property.id, sectorId);

    await expect(
      replacePropertySectorManagers(property.id, sectorId, { managers: [] }, { etag, roles: MANAGER }),
    ).rejects.toMatchObject({ status: 403, code: "FORBIDDEN" });

    const inactiveSector = sectorRefsOfType(inactiveProperty.type)[0].id;
    const inactive = await getPropertySectorManagers(inactiveProperty.id, inactiveSector);
    await expect(
      replacePropertySectorManagers(
        inactiveProperty.id,
        inactiveSector,
        { managers: [] },
        { etag: inactive.etag, roles: HR },
      ),
    ).rejects.toMatchObject({ status: 409, code: "PROPERTY_ALREADY_INACTIVE" });
  });
});

describe("histórico do setor na propriedade (só mock, DEC-020)", () => {
  it("fica disponível no modo mock", () => {
    expect(isPropertySectorHistoryAvailable()).toBe(true);
  });

  it("filtra o histórico por tipo e exporta o CSV filtrado", async () => {
    const { items } = await listPropertySectorHistory(property.id, sectorAt(1), {
      periodDays: "30",
      changeType: "collaborator",
    });
    const report = await exportPropertySectorHistory(property.id, sectorAt(1), {
      periodDays: "30",
      changeType: "collaborator",
    });

    expect(items.length).toBeGreaterThan(0);
    expect(items.every((entry) => entry.changeType === "collaborator")).toBe(true);
    expect(report.totalItems).toBe(items.length);
    expect(report.content.startsWith("﻿Data;Responsável;Alteração;Detalhe")).toBe(true);
  });
});
