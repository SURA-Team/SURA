// Cadastro, consulta, edição e inativação de setor e lista de cargos do setor
// no mock de cliente (TASK-ORG-013), conforme o contrato
// `estrutura-organizacional.openapi.yaml`.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const {
  createSector,
  getSector,
  getSectorFormOptions,
  getSectorJobTitles,
  inactivateSector,
  listSectors,
  replaceSectorJobTitles,
  updateSector,
} = require("../sectors/sectors-service");
const { listJobTitles } = require("../job-titles/job-titles-service");
const { countSectorInvitations, resetSectors } = require("../mocks/sectors-store");
const { resetJobTitles } = require("../mocks/job-titles-store");
const { resetSectorJobTitles } = require("../mocks/sector-job-titles-store");
const {
  propertyTypesOfSector,
  replaceSectorIdsOfType,
  resetPropertyTypeSectors,
  sectorIdsOfType,
} = require("../mocks/property-type-sectors-store");
const { setMockUsersServiceAvailable } = require("../mocks/fixtures/sectors-fixtures");
const { resetUsersMock } = require("../users/users-service.mock");
const { ROLES } = require("../permissions/roles");

const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };

afterEach(() => {
  resetSectors();
  resetJobTitles();
  resetSectorJobTitles();
  resetPropertyTypeSectors();
  resetUsersMock();
  setMockUsersServiceAvailable(true);
});

/** Tira o setor de todos os tipos de propriedade, como Vínculos faria. */
function detachFromPropertyTypes(sectorId) {
  for (const type of propertyTypesOfSector(sectorId)) {
    replaceSectorIdsOfType(
      type,
      sectorIdsOfType(type).filter((id) => id !== sectorId),
    );
  }
}

describe("createSector", () => {
  it("cria ativo, sem presença e com código gerado; aparece na lista e no detalhe", async () => {
    const sector = await createSector({ name: "Spa", type: "operational" }, HR);

    expect(sector).toMatchObject({
      name: "Spa",
      type: "operational",
      status: "active",
      presence: [],
      propertiesCount: 0,
      collaboratorsCount: 0,
      jobTitles: [],
    });
    expect(sector.code).toMatch(/^SET-\d{4}$/);

    const { items } = await listSectors({ search: "spa" });
    expect(items.map((item) => item.id)).toEqual([sector.id]);

    const { sector: detail, etag } = await getSector(sector.id);
    expect(detail.name).toBe("Spa");
    expect(etag).toEqual(expect.any(String));
  });

  it("recusa nome já usado, sem diferenciar maiúsculas e acentos (RN-ORG-67)", async () => {
    await expect(createSector({ name: "RECEPCAO", type: "operational" }, HR)).rejects.toMatchObject({
      status: 409,
      code: "SECTOR_ALREADY_EXISTS",
    });
  });

  it.each([
    [{ type: "operational" }, "name"],
    [{ name: "  ", type: "operational" }, "name"],
    [{ name: "Spa" }, "type"],
    [{ name: "Spa", type: "x" }, "type"],
    [{ name: "Spa", type: "operational", code: "SET-9999" }, "code"],
  ])("recusa %j com `VALIDATION_ERROR` no campo %s (RN-ORG-200)", async (input, field) => {
    await expect(createSector(input, HR)).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field },
    });
  });

  it("exige `structures.sectors.create`", async () => {
    await expect(createSector({ name: "Spa", type: "operational" }, MANAGER)).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "structures.sectors.create" },
    });
  });
});

describe("getSector e getSectorFormOptions", () => {
  it("devolve 404 `SECTOR_NOT_FOUND` para setor inexistente", async () => {
    await expect(getSector("sector-x")).rejects.toMatchObject({
      status: 404,
      code: "SECTOR_NOT_FOUND",
    });
  });

  it("devolve o setor inativo", async () => {
    const { sector } = await getSector("sector-marketing");
    expect(sector.status).toBe("inactive");
  });

  it("oferece os tipos do setor", async () => {
    const { types } = await getSectorFormOptions();
    expect(types.map((option) => option.value)).toEqual(["operational", "administrative", "support"]);
  });
});

describe("updateSector", () => {
  it("salva nome e tipo com `If-Match` e devolve a nova versão", async () => {
    const { etag } = await getSector("sector-qualidade");
    const result = await updateSector(
      "sector-qualidade",
      { name: "Qualidade e Processos", type: "support" },
      { etag, ...HR },
    );

    expect(result.sector).toMatchObject({ name: "Qualidade e Processos", type: "support" });
    expect(result.etag).not.toBe(etag);
  });

  it("exige `If-Match` (428) e recusa versão desatualizada (412)", async () => {
    const input = { name: "Qualidade", type: "administrative" };

    await expect(updateSector("sector-qualidade", input, HR)).rejects.toMatchObject({
      status: 428,
      code: "PRECONDITION_REQUIRED",
    });

    const { etag } = await getSector("sector-qualidade");
    await updateSector("sector-qualidade", input, { etag, ...HR });

    await expect(
      updateSector("sector-qualidade", input, { etag, ...HR }),
    ).rejects.toMatchObject({ status: 412, code: "PRECONDITION_FAILED" });
  });

  it("simula a outra pessoa salvando antes com o nome `conflito`", async () => {
    const { etag } = await getSector("sector-qualidade");

    await expect(
      updateSector("sector-qualidade", { name: "Conflito", type: "administrative" }, { etag, ...HR }),
    ).rejects.toMatchObject({ status: 412 });
  });

  it("recusa o nome de outro setor e aceita manter o próprio", async () => {
    const { etag } = await getSector("sector-qualidade");

    await expect(
      updateSector("sector-qualidade", { name: "Copa", type: "administrative" }, { etag, ...HR }),
    ).rejects.toMatchObject({ status: 409, code: "SECTOR_ALREADY_EXISTS" });
    await expect(
      updateSector("sector-qualidade", { name: "QUALIDADE", type: "administrative" }, { etag, ...HR }),
    ).resolves.toMatchObject({ sector: { name: "QUALIDADE" } });
  });
});

describe("inactivateSector", () => {
  it("inativa o setor sem vínculos, que some da lista padrão", async () => {
    const { etag } = await getSector("sector-qualidade");
    const result = await inactivateSector("sector-qualidade", { etag, ...HR });

    expect(result.sector.status).toBe("inactive");

    const { items } = await listSectors({ pageSize: 100 });
    expect(items.some((sector) => sector.id === "sector-qualidade")).toBe(false);
  });

  it("bloqueia o setor em tipo de propriedade, com os efeitos à parte (ADR-052)", async () => {
    const { etag } = await getSector("sector-recepcao");
    const { jobTitles } = await getSectorJobTitles("sector-recepcao");

    const error = await inactivateSector("sector-recepcao", { etag, ...HR }).catch((e) => e);

    expect(error).toMatchObject({ status: 409, code: "SECTOR_HAS_LINKED_USERS" });
    expect(error.details).toEqual({
      propertyTypes: ["hotel"],
      effects: { pendingInvitationsCount: 3, removedJobTitlesCount: jobTitles.length },
    });
  });

  it("devolve `pendingInvitationsCount` mesmo com 0", async () => {
    const { etag } = await getSector("sector-manutencao");
    const error = await inactivateSector("sector-manutencao", { etag, ...HR }).catch((e) => e);

    expect(error.details).toMatchObject({
      propertyTypes: ["hotel", "headquarters"],
      effects: { pendingInvitationsCount: 0 },
    });
  });

  it("inativa o setor sem tipo com colaboradores, convites e cargos; os cargos saem só da lista dele (cenário 4)", async () => {
    detachFromPropertyTypes("sector-recepcao");
    const { jobTitles, etag: jobTitlesEtag } = await getSectorJobTitles("sector-recepcao");
    const shared = jobTitles[0].id;
    const governanca = await getSectorJobTitles("sector-governanca");
    await replaceSectorJobTitles(
      "sector-governanca",
      { jobTitleIds: [...governanca.jobTitles.map((item) => item.id), shared] },
      { etag: governanca.etag, ...HR },
    );
    expect(jobTitles.length).toBeGreaterThan(0);
    expect(jobTitlesEtag).toBeTruthy();

    const { etag } = await getSector("sector-recepcao");
    const result = await inactivateSector("sector-recepcao", { etag, ...HR });

    expect(result.sector.status).toBe("inactive");
    expect((await getSectorJobTitles("sector-recepcao")).jobTitles).toEqual([]);
    const after = await getSectorJobTitles("sector-governanca");
    expect(after.jobTitles.map((item) => item.id)).toContain(shared);
    const { items } = await listJobTitles({ pageSize: 100 }, HR);
    expect(items.find((item) => item.id === shared)?.status).toBe("active");
  });

  it("cancela os convites pendentes do setor inativado (cenário 6)", async () => {
    detachFromPropertyTypes("sector-recepcao");
    expect(countSectorInvitations("sector-recepcao")).toBeGreaterThan(0);

    const { etag } = await getSector("sector-recepcao");
    await inactivateSector("sector-recepcao", { etag, ...HR });

    expect(countSectorInvitations("sector-recepcao")).toBe(0);
  });

  it("com o Serviço de Usuários fora do ar, 503 e nada muda (cenário 7)", async () => {
    detachFromPropertyTypes("sector-recepcao");
    const before = await getSectorJobTitles("sector-recepcao");
    const invitations = countSectorInvitations("sector-recepcao");
    setMockUsersServiceAvailable(false);

    const { etag } = await getSector("sector-recepcao");
    await expect(inactivateSector("sector-recepcao", { etag, ...HR })).rejects.toMatchObject({
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });

    expect((await getSector("sector-recepcao")).sector.status).toBe("active");
    // Com o serviço de volta, os cargos vêm com as mesmas contagens (SPEC-011).
    setMockUsersServiceAvailable(true);
    expect((await getSectorJobTitles("sector-recepcao")).jobTitles).toEqual(before.jobTitles);
    expect(countSectorInvitations("sector-recepcao")).toBe(invitations);
  });

  it("recusa o setor já inativo com `SECTOR_ALREADY_INACTIVE`", async () => {
    const { etag } = await getSector("sector-marketing");

    await expect(inactivateSector("sector-marketing", { etag, ...HR })).rejects.toMatchObject({
      status: 409,
      code: "SECTOR_ALREADY_INACTIVE",
    });
  });
});

describe("cargos do setor", () => {
  it("lê a lista com `ETag` e a substitui por inteiro (RN-ORG-201)", async () => {
    const { jobTitles, etag } = await getSectorJobTitles("sector-qualidade");
    expect(jobTitles).toEqual([]);

    const result = await replaceSectorJobTitles(
      "sector-qualidade",
      { jobTitleIds: ["job-title-hr-analyst", "job-title-hr-analyst"] },
      { etag, ...HR },
    );

    expect(result.jobTitles.map((jobTitle) => jobTitle.id)).toEqual(["job-title-hr-analyst"]);
    expect(result.etag).not.toBe(etag);
  });

  it("aceita o mesmo cargo em vários setores", async () => {
    const reception = await getSectorJobTitles("sector-recepcao");
    const quality = await getSectorJobTitles("sector-qualidade");

    await replaceSectorJobTitles(
      "sector-qualidade",
      { jobTitleIds: ["job-title-receptionist"] },
      { etag: quality.etag, ...HR },
    );

    const { jobTitles } = await getSectorJobTitles("sector-recepcao");
    expect(jobTitles).toEqual(reception.jobTitles);
    expect(jobTitles.some((jobTitle) => jobTitle.id === "job-title-receptionist")).toBe(true);
  });

  it("recusa cargo inativo novo com 400 e mantém o inativo que já está na lista", async () => {
    const quality = await getSectorJobTitles("sector-qualidade");
    await expect(
      replaceSectorJobTitles(
        "sector-qualidade",
        { jobTitleIds: ["job-title-night-auditor"] },
        { etag: quality.etag, ...HR },
      ),
    ).rejects.toMatchObject({ status: 400, details: { field: "jobTitleIds" } });

    const reception = await getSectorJobTitles("sector-recepcao");
    const ids = reception.jobTitles.map((jobTitle) => jobTitle.id);
    expect(ids).toContain("job-title-night-auditor");

    await expect(
      replaceSectorJobTitles("sector-recepcao", { jobTitleIds: ids }, { etag: reception.etag, ...HR }),
    ).resolves.toMatchObject({ sectorId: "sector-recepcao" });
  });

  it("bloqueia a retirada de cargo com ocupantes, sem aplicar nada", async () => {
    const { jobTitles, etag } = await getSectorJobTitles("sector-recepcao");
    const ids = jobTitles.map((jobTitle) => jobTitle.id);

    await expect(
      replaceSectorJobTitles(
        "sector-recepcao",
        { jobTitleIds: ids.filter((id) => id !== "job-title-receptionist") },
        { etag, ...HR },
      ),
    ).rejects.toMatchObject({
      status: 409,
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
        effects: { pendingInvitationsCount: 0 },
      },
    });

    const after = await getSectorJobTitles("sector-recepcao");
    expect(after.jobTitles.map((jobTitle) => jobTitle.id)).toEqual(ids);
  });

  // SPEC-008 (D8): convites pendentes não impedem a retirada.
  it("grava a retirada de cargo só com convites pendentes", async () => {
    const { jobTitles, etag } = await getSectorJobTitles("sector-recepcao");
    const ids = jobTitles.map((jobTitle) => jobTitle.id);
    expect(ids).toContain("job-title-concierge");

    // Concierge tem 1 convite pendente e nenhum ocupante.
    const result = await replaceSectorJobTitles(
      "sector-recepcao",
      { jobTitleIds: ids.filter((id) => id !== "job-title-concierge") },
      { etag, ...HR },
    );

    expect(result.jobTitles.map((jobTitle) => jobTitle.id)).not.toContain("job-title-concierge");
  });

  it("soma no 409 os convites dos cargos retirados, com e sem ocupantes", async () => {
    const { jobTitles, etag } = await getSectorJobTitles("sector-recepcao");
    const ids = jobTitles.map((jobTitle) => jobTitle.id);

    const error = await replaceSectorJobTitles(
      "sector-recepcao",
      {
        jobTitleIds: ids.filter(
          (id) => id !== "job-title-receptionist" && id !== "job-title-concierge",
        ),
      },
      { etag, ...HR },
    ).catch((caught) => caught);

    expect(error).toMatchObject({ status: 409, code: "JOB_TITLE_HAS_LINKED_USERS" });
    expect(error.details.jobTitles.map((jobTitle) => jobTitle.id)).toEqual(["job-title-receptionist"]);
    expect(error.details.effects).toEqual({ pendingInvitationsCount: 1 });
  });

  it("recusa com 503 a retirada com o Serviço de Usuários indisponível, sem aplicar nada", async () => {
    const before = await getSectorJobTitles("sector-copa");
    const ids = before.jobTitles.map((jobTitle) => jobTitle.id);
    expect(ids).toContain("job-title-kitchen-assistant");

    await expect(
      replaceSectorJobTitles(
        "sector-copa",
        { jobTitleIds: ids.filter((id) => id !== "job-title-kitchen-assistant") },
        { etag: before.etag, ...HR },
      ),
    ).rejects.toMatchObject({ status: 503, code: "SERVICE_UNAVAILABLE" });
    await expect(getSectorJobTitles("sector-copa")).resolves.toEqual(before);
  });

  it("recusa setor inativo, versão desatualizada e falta de permissão", async () => {
    const marketing = await getSectorJobTitles("sector-marketing");
    await expect(
      replaceSectorJobTitles("sector-marketing", { jobTitleIds: [] }, { etag: marketing.etag, ...HR }),
    ).rejects.toMatchObject({ status: 409, code: "SECTOR_ALREADY_INACTIVE" });

    await expect(
      replaceSectorJobTitles("sector-qualidade", { jobTitleIds: [] }, { etag: '"velho"', ...HR }),
    ).rejects.toMatchObject({ status: 412 });

    const quality = await getSectorJobTitles("sector-qualidade");
    await expect(
      replaceSectorJobTitles("sector-qualidade", { jobTitleIds: [] }, { etag: quality.etag, ...MANAGER }),
    ).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "structures.sectorJobTitles.update" },
    });
  });

  it("a lista nova vale para o filtro `sectorType` do catálogo", async () => {
    const before = await listJobTitles({ sectorType: "administrative", pageSize: 100 }, HR);
    expect(before.items.some((item) => item.id === "job-title-concierge")).toBe(false);

    const { etag } = await getSectorJobTitles("sector-qualidade");
    await replaceSectorJobTitles(
      "sector-qualidade",
      { jobTitleIds: ["job-title-concierge"] },
      { etag, ...HR },
    );

    const after = await listJobTitles({ sectorType: "administrative", pageSize: 100 }, HR);
    expect(after.items.some((item) => item.id === "job-title-concierge")).toBe(true);
  });
});
