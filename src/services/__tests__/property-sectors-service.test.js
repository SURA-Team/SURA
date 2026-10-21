// Setor na propriedade (PROP 05, 05.1 e 05.2): só mock, sem contrato.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  exportPropertySectorHistory,
  getPropertySector,
  inactivatePropertySector,
  listPropertySectorHistory,
  listPropertySectorManagerCandidates,
  replacePropertySectorManagers,
} = require("../property-sectors/property-sectors-service");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");
const { ROLES } = require("../permissions/roles");

const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };
const property = MOCK_PROPERTIES[0];
const [sector, otherSector] = property.sectors;

describe("setor na propriedade (mock)", () => {
  it("devolve resumo, responsáveis, até 5 colaboradores e o histórico recente", async () => {
    const data = await getPropertySector(property.id, sector.id);

    expect(data).toMatchObject({
      property: { id: property.id, name: property.name },
      sector: { id: sector.id, name: sector.name, status: "active" },
    });
    expect(data.collaborators.length).toBeLessThanOrEqual(5);
    expect(data.managers).toHaveLength(1);
    expect(data.recentHistory.length).toBeLessThanOrEqual(3);
  });

  it("recusa setor que não é da propriedade", async () => {
    await expect(getPropertySector(property.id, "sector-inexistente")).rejects.toMatchObject({
      status: 404,
      code: "SECTOR_NOT_FOUND",
    });
  });

  it("substitui a lista de responsáveis e registra no histórico", async () => {
    const { items } = await listPropertySectorManagerCandidates(property.id, sector.id);
    const next = items[1];

    const data = await replacePropertySectorManagers(
      property.id,
      sector.id,
      { managerIds: [next.id] },
      HR,
    );

    expect(data.managers.map((manager) => manager.id)).toEqual([next.id]);
    expect(data.recentHistory[0].changeType).toBe("manager");
  });

  it("recusa responsável de fora da equipe e quem não pode editar", async () => {
    await expect(
      replacePropertySectorManagers(property.id, sector.id, { managerIds: ["x"] }, HR),
    ).rejects.toMatchObject({ code: "VALIDATION_ERROR" });
    await expect(
      replacePropertySectorManagers(property.id, sector.id, { managerIds: [] }, MANAGER),
    ).rejects.toMatchObject({ status: 403, code: "FORBIDDEN" });
  });

  it("filtra o histórico por tipo e exporta o CSV filtrado", async () => {
    const { items } = await listPropertySectorHistory(property.id, otherSector.id, {
      periodDays: "30",
      changeType: "collaborator",
    });
    const report = await exportPropertySectorHistory(property.id, otherSector.id, {
      periodDays: "30",
      changeType: "collaborator",
    });

    expect(items.length).toBeGreaterThan(0);
    expect(items.every((entry) => entry.changeType === "collaborator")).toBe(true);
    expect(report.totalItems).toBe(items.length);
    expect(report.content.startsWith("﻿Data;Responsável;Alteração;Detalhe")).toBe(true);
  });

  it("inativa o setor uma vez", async () => {
    const data = await inactivatePropertySector(property.id, otherSector.id, HR);

    expect(data.sector.status).toBe("inactive");
    await expect(inactivatePropertySector(property.id, otherSector.id, HR)).rejects.toMatchObject({
      code: "SECTOR_ALREADY_INACTIVE",
    });
  });
});
