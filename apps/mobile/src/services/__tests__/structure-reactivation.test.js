// Reativação de cargo, setor e propriedade nos serviços (TASK-ORG-024): o mock
// segue as regras do contrato `estrutura-organizacional.openapi.yaml`, e a API
// real chama a operação certa, com `If-Match` e o corpo do contrato.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

const { apiRequest } = require("../http/client");
const jobTitlesApi = require("../job-titles/job-titles-service.api");
const sectorsApi = require("../sectors/sectors-service.api");
const propertiesApi = require("../properties/properties-service.api");
const {
  activateJobTitle,
  getJobTitle,
} = require("../job-titles/job-titles-service");
const { activateSector, getSector } = require("../sectors/sectors-service");
const { activateProperty, getProperty } = require("../properties/properties-service");
const { resetJobTitles } = require("../mocks/job-titles-store");
const { resetSectors } = require("../mocks/sectors-store");
const { MOCK_PROPERTY_MANAGERS } = require("../mocks/fixtures/property-form-fixtures");

const ADMIN = { roles: ["admin"] };
const MANAGER = { roles: ["manager"] };
// Fixtures inativas: "Auditor Noturno", "Marketing" e as propriedades de Porto
// Velho e de São Luís. As propriedades não têm `reset` no mock, então cada
// teste que muda uma usa a sua.
const INACTIVE_JOB_TITLE = "job-title-night-auditor";
const INACTIVE_SECTOR = "sector-marketing";
const INACTIVE_PROPERTY = "property-6";
const OTHER_INACTIVE_PROPERTY = "property-13";

beforeEach(() => {
  apiRequest.mockReset();
});

afterEach(() => {
  resetJobTitles();
  resetSectors();
});

describe("activateJobTitle (mock)", () => {
  it("reativa o cargo inativo", async () => {
    const result = await activateJobTitle(INACTIVE_JOB_TITLE, ADMIN);

    expect(result.status).toBe("active");
    expect((await getJobTitle(INACTIVE_JOB_TITLE, ADMIN)).status).toBe("active");
  });

  it("recusa o cargo ativo com 409 JOB_TITLE_ALREADY_ACTIVE", async () => {
    await activateJobTitle(INACTIVE_JOB_TITLE, ADMIN);

    await expect(activateJobTitle(INACTIVE_JOB_TITLE, ADMIN)).rejects.toMatchObject({
      status: 409,
      code: "JOB_TITLE_ALREADY_ACTIVE",
    });
  });

  it("recusa sem `structures.jobTitles.update`", async () => {
    await expect(activateJobTitle(INACTIVE_JOB_TITLE, MANAGER)).rejects.toMatchObject({
      code: "FORBIDDEN",
    });
  });
});

describe("activateSector (mock)", () => {
  it("reativa o setor inativo com o `ETag` da leitura", async () => {
    const { etag } = await getSector(INACTIVE_SECTOR);
    const result = await activateSector(INACTIVE_SECTOR, { etag, ...ADMIN });

    expect(result.sector.status).toBe("active");
    expect(result.etag).not.toBe(etag);
  });

  it("recusa o setor ativo com 409 SECTOR_ALREADY_ACTIVE", async () => {
    const { etag } = await getSector("sector-recepcao");

    await expect(
      activateSector("sector-recepcao", { etag, ...ADMIN }),
    ).rejects.toMatchObject({ status: 409, code: "SECTOR_ALREADY_ACTIVE" });
  });

  it("recusa a versão desatualizada com 412", async () => {
    await expect(
      activateSector(INACTIVE_SECTOR, { etag: '"velho"', ...ADMIN }),
    ).rejects.toMatchObject({ status: 412, code: "PRECONDITION_FAILED" });
  });

  it("recusa sem `structures.sectors.update`", async () => {
    const { etag } = await getSector(INACTIVE_SECTOR);

    await expect(
      activateSector(INACTIVE_SECTOR, { etag, ...MANAGER }),
    ).rejects.toMatchObject({ code: "FORBIDDEN" });
  });
});

describe("activateProperty (mock)", () => {
  const manager = MOCK_PROPERTY_MANAGERS[0];

  it("reativa como `active`, com o responsável escolhido", async () => {
    const { etag } = await getProperty(INACTIVE_PROPERTY);
    const result = await activateProperty(
      INACTIVE_PROPERTY,
      { managerId: manager.id },
      { etag, ...ADMIN },
    );

    expect(result.property).toEqual(
      expect.objectContaining({ status: "active", managerId: manager.id, managerName: manager.name }),
    );
  });

  it("recusa sem responsável com 400 em `managerId`", async () => {
    const { etag } = await getProperty(OTHER_INACTIVE_PROPERTY);

    await expect(
      activateProperty(OTHER_INACTIVE_PROPERTY, { managerId: "" }, { etag, ...ADMIN }),
    ).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "managerId" },
    });
  });

  it("recusa a propriedade que não está inativa com 409 PROPERTY_NOT_INACTIVE", async () => {
    const { etag } = await getProperty("property-1");

    await expect(
      activateProperty("property-1", { managerId: manager.id }, { etag, ...ADMIN }),
    ).rejects.toMatchObject({ status: 409, code: "PROPERTY_NOT_INACTIVE" });
  });
});

describe("reativação na API real", () => {
  it("activateJobTitle: POST sem corpo e sem `If-Match`", async () => {
    apiRequest.mockResolvedValue({ id: "j1", status: "active" });

    await jobTitlesApi.activateJobTitle("j 1");

    expect(apiRequest).toHaveBeenCalledWith("/job-titles/j%201/activate", {
      method: "POST",
      authenticated: true,
    });
  });

  it("activateSector: POST com `If-Match`, devolvendo o novo `ETag`", async () => {
    apiRequest.mockResolvedValue({ data: { id: "s1" }, etag: '"2"' });

    await expect(sectorsApi.activateSector("s1", { etag: '"1"' })).resolves.toEqual({
      sector: { id: "s1" },
      etag: '"2"',
    });
    expect(apiRequest).toHaveBeenCalledWith("/sectors/s1/activate", {
      method: "POST",
      authenticated: true,
      headers: { "If-Match": '"1"' },
      withEtag: true,
    });
  });

  it("activateProperty: POST com `managerId` no corpo e `If-Match`", async () => {
    apiRequest.mockResolvedValue({ data: { id: "p1" }, etag: '"3"' });

    await expect(
      propertiesApi.activateProperty("p1", { managerId: "u1" }, { etag: '"2"' }),
    ).resolves.toEqual({ property: { id: "p1" }, etag: '"3"' });
    expect(apiRequest).toHaveBeenCalledWith("/properties/p1/activate", {
      method: "POST",
      authenticated: true,
      body: { managerId: "u1" },
      headers: { "If-Match": '"2"' },
      withEtag: true,
    });
  });
});
