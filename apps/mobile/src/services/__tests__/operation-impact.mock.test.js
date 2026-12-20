// Consultas prévias, `effects` e bloqueios do ADR-052 no mock de cliente
// (SPEC-010, FR-017, D6 a D8, D16, D19 e D25): a consulta devolve o mesmo
// `code` e `details` da recusa, e a ação concluída informa quantos convites
// cancelou.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const {
  activateJobTitle,
  getJobTitle,
  getJobTitleInactivationImpact,
  inactivateJobTitle,
} = require("../job-titles/job-titles-service");
const {
  getProperty,
  getPropertyInactivationImpact,
  inactivateProperty,
} = require("../properties/properties-service");
const {
  getPropertyTypeSectors,
  getPropertyTypeSectorsRemovalImpact,
  getSector,
  getSectorInactivationImpact,
  getSectorJobTitles,
  getSectorJobTitlesRemovalImpact,
  inactivateSector,
  replacePropertyTypeSectors,
  replaceSectorJobTitles,
} = require("../sectors/sectors-service");
const { resetPropertiesMock } = require("../properties/properties-service.mock");
const { resetUsersMock } = require("../users/users-service.mock");
const { listUsers } = require("../users/users-service");
const { PENDING_INVITATION_FILTER } = require("../users/user-status");
const { resetJobTitles } = require("../mocks/job-titles-store");
const {
  replaceSectorIdsOfType,
  resetPropertyTypeSectors,
  sectorIdsOfType,
} = require("../mocks/property-type-sectors-store");
const { resetSectorJobTitles } = require("../mocks/sector-job-titles-store");
const { resetSectors } = require("../mocks/sectors-store");
const { ROLES } = require("../permissions/roles");

const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };
const NO_CANCELLATION = { cancelledInvitationsCount: 0 };

afterEach(() => {
  resetJobTitles();
  resetPropertiesMock();
  resetPropertyTypeSectors();
  resetSectorJobTitles();
  resetSectors();
  resetUsersMock();
});

const idsOf = (items) => items.map((item) => item.id);
const refusalOf = (promise) => promise.then(() => null, (error) => error);

/** A consulta prévia e a recusa trazem o mesmo código e o mesmo `details`. */
function expectSameBlock(impact, error) {
  expect(impact.blocked).toBe(true);
  expect(error).toMatchObject({ status: 409, code: impact.code });
  expect(error.details).toEqual(impact.details);
}

async function retireFromType(type, sectorId) {
  const { sectors, etag } = await getPropertyTypeSectors(type);

  return replacePropertyTypeSectors(
    type,
    { sectorIds: idsOf(sectors).filter((id) => id !== sectorId) },
    { etag, ...HR },
  );
}

async function retireFromSector(sectorId, jobTitleIds) {
  const { jobTitles, etag } = await getSectorJobTitles(sectorId);

  return replaceSectorJobTitles(
    sectorId,
    { jobTitleIds: idsOf(jobTitles).filter((id) => !jobTitleIds.includes(id)) },
    { etag, ...HR },
  );
}

/** Põe o setor no tipo sem passar pela tela. */
function addToType(type, sectorId) {
  replaceSectorIdsOfType(type, [...sectorIdsOfType(type), sectorId]);
}

describe("inativação de propriedade", () => {
  it("bloqueada por usuários: a consulta devolve o mesmo da recusa", async () => {
    const { etag } = await getProperty("property-4");
    const impact = await getPropertyInactivationImpact("property-4", HR);

    expect(impact).toEqual({
      blocked: true,
      code: "PROPERTY_HAS_LINKED_USERS",
      details: {
        linkedUsersCount: expect.any(Number),
        effects: { pendingInvitationsCount: expect.any(Number) },
      },
    });
    expectSameBlock(impact, await refusalOf(inactivateProperty("property-4", { etag, ...HR })));
    // A consulta e a recusa não mudam nada.
    await expect(getPropertyInactivationImpact("property-4", HR)).resolves.toEqual(impact);
    await expect(getProperty("property-4")).resolves.toMatchObject({ etag });
  });

  it("só com convites, conclui e os cancela", async () => {
    // Rede Andrade Natal: um convite pendente e nenhum usuário com vínculo.
    const { etag } = await getProperty("property-10");
    const otherProperty = await getPropertyInactivationImpact("property-4", HR);
    expect(otherProperty.details.effects.pendingInvitationsCount).toBeGreaterThan(0);

    await expect(getPropertyInactivationImpact("property-10", HR)).resolves.toEqual({
      blocked: false,
      code: null,
      details: { linkedUsersCount: 0, effects: { pendingInvitationsCount: 1 } },
    });

    const result = await inactivateProperty("property-10", { etag, ...HR });

    expect(result.property.status).toBe("inactive");
    expect(result.effects).toEqual({ cancelledInvitationsCount: 1 });
    // A listagem mostra o convite cancelado (DEC-072 q6): o que não pode sobrar é convite pendente.
    const { pagination } = await listUsers(
      {
        page: 1,
        pageSize: 10,
        filters: { propertyId: "property-10", status: [PENDING_INVITATION_FILTER] },
      },
      HR,
    );
    expect(pagination.totalItems).toBe(0);
    // Os convites das outras propriedades continuam pendentes.
    await expect(getPropertyInactivationImpact("property-4", HR)).resolves.toEqual(otherProperty);
  });

  it("recusa a já inativa e a falta de permissão, como a ação", async () => {
    await expect(getPropertyInactivationImpact("property-6", HR)).rejects.toMatchObject({
      status: 409,
      code: "PROPERTY_ALREADY_INACTIVE",
    });
    await expect(getPropertyInactivationImpact("property-4", MANAGER)).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "structures.properties.update" },
    });
    await expect(getPropertyInactivationImpact("property-x", HR)).rejects.toMatchObject({
      status: 404,
      code: "PROPERTY_NOT_FOUND",
    });
  });
});

describe("inativação de setor", () => {
  it("bloqueada só pelo tipo de propriedade, com os efeitos à parte", async () => {
    const { etag } = await getSector("sector-recepcao");
    const { jobTitles } = await getSectorJobTitles("sector-recepcao");
    const impact = await getSectorInactivationImpact("sector-recepcao", HR);

    expect(impact).toEqual({
      blocked: true,
      code: "SECTOR_HAS_LINKED_USERS",
      details: {
        propertyTypes: ["hotel"],
        effects: { pendingInvitationsCount: 3, removedJobTitlesCount: jobTitles.length },
      },
    });
    expectSameBlock(impact, await refusalOf(inactivateSector("sector-recepcao", { etag, ...HR })));
  });

  it("fora dos tipos, usuários e convites não bloqueiam: cancela e esvazia a lista de cargos", async () => {
    replaceSectorIdsOfType(
      "hotel",
      sectorIdsOfType("hotel").filter((id) => id !== "sector-governanca"),
    );
    const { etag } = await getSector("sector-governanca");
    const before = await getSectorJobTitles("sector-governanca");
    const laundry = await getSectorJobTitles("sector-lavanderia");
    expect(idsOf(before.jobTitles)).toContain("job-title-room-attendant");

    await expect(getSectorInactivationImpact("sector-governanca", HR)).resolves.toEqual({
      blocked: false,
      code: null,
      details: {
        propertyTypes: [],
        effects: { pendingInvitationsCount: 0, removedJobTitlesCount: before.jobTitles.length },
      },
    });

    const result = await inactivateSector("sector-governanca", { etag, ...HR });

    expect(result).toMatchObject({ sector: { status: "inactive" }, effects: NO_CANCELLATION });
    const after = await getSectorJobTitles("sector-governanca");
    expect(after.jobTitles).toEqual([]);
    expect(after.etag).not.toBe(before.etag);
    // O cargo continua ativo e na lista do outro setor.
    await expect(getJobTitle("job-title-room-attendant", HR)).resolves.toMatchObject({
      status: "active",
    });
    await expect(getSectorJobTitles("sector-lavanderia")).resolves.toEqual(laundry);
  });

  it("informa os convites cancelados, que não são contados de novo", async () => {
    const { etag } = await getSector("sector-qualidade");
    const impact = await getSectorInactivationImpact("sector-qualidade", HR);
    expect(impact).toMatchObject({
      blocked: false,
      details: { effects: { pendingInvitationsCount: 2, removedJobTitlesCount: 0 } },
    });

    const result = await inactivateSector("sector-qualidade", { etag, ...HR });

    expect(result.effects).toEqual({ cancelledInvitationsCount: 2 });
    addToType("hotel", "sector-qualidade");
    await expect(
      getPropertyTypeSectorsRemovalImpact("hotel", { sectorIds: ["sector-qualidade"] }, HR),
    ).resolves.toMatchObject({ details: { effects: { pendingInvitationsCount: 0 } } });
  });

  it("recusa o já inativo e a falta de permissão, como a ação", async () => {
    await expect(getSectorInactivationImpact("sector-marketing", HR)).rejects.toMatchObject({
      status: 409,
      code: "SECTOR_ALREADY_INACTIVE",
    });
    await expect(getSectorInactivationImpact("sector-qualidade", MANAGER)).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "structures.sectors.update" },
    });
  });
});

describe("inativação de cargo", () => {
  it("bloqueada só pelos ocupantes, com convites e cargos de baixo à parte", async () => {
    const impact = await getJobTitleInactivationImpact("job-title-room-attendant", HR);

    expect(impact).toEqual({
      blocked: true,
      code: "JOB_TITLE_HAS_LINKED_USERS",
      details: {
        linkedUsersCount: 12,
        effects: { pendingInvitationsCount: 1, subordinatesCount: 0 },
      },
    });
    expectSameBlock(impact, await refusalOf(inactivateJobTitle("job-title-room-attendant", HR)));
  });

  it("convites não bloqueiam: são cancelados e não voltam na reativação", async () => {
    await expect(getJobTitleInactivationImpact("job-title-concierge", HR)).resolves.toEqual({
      blocked: false,
      code: null,
      details: {
        linkedUsersCount: 0,
        effects: { pendingInvitationsCount: 1, subordinatesCount: 0 },
      },
    });

    const result = await inactivateJobTitle("job-title-concierge", HR);

    expect(result).toMatchObject({
      id: "job-title-concierge",
      status: "inactive",
      effects: { cancelledInvitationsCount: 1 },
    });
    // `effects` é da resposta da ação, e não do cargo.
    await expect(getJobTitle("job-title-concierge", HR)).resolves.not.toHaveProperty("effects");
    await activateJobTitle("job-title-concierge", HR);
    await expect(getJobTitleInactivationImpact("job-title-concierge", HR)).resolves.toMatchObject({
      details: { effects: { pendingInvitationsCount: 0 } },
    });
  });

  it("os cargos diretamente abaixo, ativos e inativos, passam ao superior do inativado", async () => {
    await expect(
      getJobTitleInactivationImpact("job-title-reception-manager", HR),
    ).resolves.toMatchObject({ blocked: false, details: { effects: { subordinatesCount: 3 } } });

    await inactivateJobTitle("job-title-reception-manager", HR);

    for (const id of ["receptionist", "concierge", "night-auditor"]) {
      await expect(getJobTitle(`job-title-${id}`, HR)).resolves.toMatchObject({
        parentJobTitleId: "job-title-hotel-manager",
      });
    }
  });

  it("no topo da árvore, os cargos diretamente abaixo passam ao topo, e os demais não mudam", async () => {
    const result = await inactivateJobTitle("job-title-hotel-manager", HR);

    expect(result.effects).toEqual(NO_CANCELLATION);
    await expect(getJobTitle("job-title-reception-manager", HR)).resolves.toMatchObject({
      parentJobTitleId: null,
      status: "active",
    });
    await expect(getJobTitle("job-title-receptionist", HR)).resolves.toMatchObject({
      parentJobTitleId: "job-title-reception-manager",
    });
  });

  it("recusa o já inativo e a falta de permissão, como a ação", async () => {
    await expect(getJobTitleInactivationImpact("job-title-night-auditor", HR)).rejects.toMatchObject({
      status: 409,
      code: "JOB_TITLE_ALREADY_INACTIVE",
    });
    await expect(getJobTitleInactivationImpact("job-title-concierge", MANAGER)).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "structures.jobTitles.update" },
    });
  });
});

describe("retirada de setor do tipo", () => {
  it("bloqueada por usuários, com os convites por propriedade e o total da operação", async () => {
    addToType("hotel", "sector-qualidade");
    const sectorIds = ["sector-recepcao", "sector-qualidade"];
    const impact = await getPropertyTypeSectorsRemovalImpact("hotel", { sectorIds }, HR);

    expect(impact).toMatchObject({ blocked: true, code: "SECTOR_HAS_LINKED_USERS" });
    // Qualidade não tem usuários: fica fora de `sectors`, e os convites dela entram no total.
    expect(idsOf(impact.details.sectors)).toEqual(["sector-recepcao"]);
    expect(impact.details.effects).toEqual({ pendingInvitationsCount: 5 });
    const [{ properties }] = impact.details.sectors;
    expect(properties.every((property) => property.linkedUsersCount > 0)).toBe(true);
    expect(
      properties.reduce((sum, property) => sum + property.effects.pendingInvitationsCount, 0),
    ).toBe(3);

    const { sectors, etag } = await getPropertyTypeSectors("hotel");
    const error = await refusalOf(
      replacePropertyTypeSectors(
        "hotel",
        { sectorIds: idsOf(sectors).filter((id) => !sectorIds.includes(id)) },
        { etag, ...HR },
      ),
    );
    expectSameBlock(impact, error);
    // A consulta tambem traz `propertiesCount` (SPEC-011).
    await expect(getPropertyTypeSectors("hotel")).resolves.toMatchObject({
      type: "hotel",
      sectors,
      etag,
    });
  });

  it("só com convites, conclui e os cancela; a que só acrescenta devolve zero", async () => {
    const { sectors, etag } = await getPropertyTypeSectors("hotel");
    const added = await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...idsOf(sectors), "sector-qualidade"] },
      { etag, ...HR },
    );
    expect(added.effects).toEqual(NO_CANCELLATION);

    await expect(
      getPropertyTypeSectorsRemovalImpact("hotel", { sectorIds: ["sector-qualidade"] }, HR),
    ).resolves.toEqual({
      blocked: false,
      code: null,
      details: { sectors: [], effects: { pendingInvitationsCount: 2 } },
    });

    const removed = await retireFromType("hotel", "sector-qualidade");

    expect(removed).toMatchObject({
      type: "hotel",
      sectors,
      effects: { cancelledInvitationsCount: 2 },
    });
    await expect(getSectorInactivationImpact("sector-qualidade", HR)).resolves.toMatchObject({
      details: { effects: { pendingInvitationsCount: 0 } },
    });
  });

  it("recusa com 400 em `sectorId` a lista vazia, longa demais ou com setor fora do tipo", async () => {
    const invalid = [
      undefined,
      [],
      ["sector-qualidade"],
      ["sector-recepcao", "sector-inexistente"],
      Array.from({ length: 101 }, () => "sector-recepcao"),
    ];

    for (const sectorIds of invalid) {
      await expect(
        getPropertyTypeSectorsRemovalImpact("hotel", { sectorIds }, HR),
      ).rejects.toMatchObject({
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "sectorId" },
      });
    }
  });

  it("exige a permissão da alteração", async () => {
    await expect(
      getPropertyTypeSectorsRemovalImpact("hotel", { sectorIds: ["sector-recepcao"] }, MANAGER),
    ).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "structures.propertyTypeSectors.update" },
    });
  });
});

describe("retirada de cargo da lista do setor", () => {
  it("bloqueada pelos ocupantes, com o total dos convites da operação", async () => {
    const jobTitleIds = ["job-title-receptionist", "job-title-concierge"];
    const impact = await getSectorJobTitlesRemovalImpact("sector-recepcao", { jobTitleIds }, HR);

    expect(impact).toEqual({
      blocked: true,
      code: "JOB_TITLE_HAS_LINKED_USERS",
      details: {
        jobTitles: [
          {
            id: "job-title-receptionist",
            name: "Recepcionista",
            linkedUsersCount: 6,
            effects: { pendingInvitationsCount: 0 },
          },
        ],
        effects: { pendingInvitationsCount: 1 },
      },
    });
    expectSameBlock(impact, await refusalOf(retireFromSector("sector-recepcao", jobTitleIds)));
  });

  it("só com convites, conclui e os cancela; a que só acrescenta devolve zero", async () => {
    const jobTitleIds = ["job-title-concierge"];

    await expect(
      getSectorJobTitlesRemovalImpact("sector-recepcao", { jobTitleIds }, HR),
    ).resolves.toEqual({
      blocked: false,
      code: null,
      details: { jobTitles: [], effects: { pendingInvitationsCount: 1 } },
    });

    const removed = await retireFromSector("sector-recepcao", jobTitleIds);

    expect(removed.effects).toEqual({ cancelledInvitationsCount: 1 });
    expect(idsOf(removed.jobTitles)).not.toContain("job-title-concierge");

    const added = await replaceSectorJobTitles(
      "sector-recepcao",
      { jobTitleIds: [...idsOf(removed.jobTitles), "job-title-concierge"] },
      { etag: removed.etag, ...HR },
    );
    expect(added.effects).toEqual(NO_CANCELLATION);
    // O convite cancelado não volta com o cargo.
    await expect(
      getSectorJobTitlesRemovalImpact("sector-recepcao", { jobTitleIds }, HR),
    ).resolves.toMatchObject({ details: { effects: { pendingInvitationsCount: 0 } } });
  });

  it("recusa com 400 em `jobTitleId` a lista vazia e o cargo fora da lista atual", async () => {
    for (const jobTitleIds of [undefined, [], ["job-title-hr-analyst"]]) {
      await expect(
        getSectorJobTitlesRemovalImpact("sector-recepcao", { jobTitleIds }, HR),
      ).rejects.toMatchObject({
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "jobTitleId" },
      });
    }
  });

  it("recusa o setor inativo e a falta de permissão, como a ação", async () => {
    const jobTitleIds = ["job-title-concierge"];

    await expect(
      getSectorJobTitlesRemovalImpact("sector-marketing", { jobTitleIds }, HR),
    ).rejects.toMatchObject({ status: 409, code: "SECTOR_ALREADY_INACTIVE" });
    await expect(
      getSectorJobTitlesRemovalImpact("sector-recepcao", { jobTitleIds }, MANAGER),
    ).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "structures.sectorJobTitles.update" },
    });
  });
});
