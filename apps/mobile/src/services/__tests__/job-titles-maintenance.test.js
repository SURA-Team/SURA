// Cadastro, consulta, edição e inativação de cargo no mock de cliente
// (TASK-ORG-013), conforme o contrato `estrutura-organizacional.openapi.yaml`.
// O cargo não tem controle otimista (TASK-DOC-042).
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  createJobTitle,
  getJobTitle,
  inactivateJobTitle,
  listJobTitles,
  updateJobTitle,
} = require("../job-titles/job-titles-service.mock");
const { resetJobTitles } = require("../mocks/job-titles-store");
const { ROLES } = require("../permissions/roles");

const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };

afterEach(() => {
  resetJobTitles();
});

describe("createJobTitle", () => {
  it("cria ativo, com código gerado e sem setor; aparece na busca por trecho", async () => {
    const jobTitle = await createJobTitle(
      { name: "Sommelier", description: "Cuida da carta de vinhos." },
      HR,
    );

    expect(jobTitle).toEqual({
      id: expect.any(String),
      code: expect.stringMatching(/^CAR-\d{4}$/),
      name: "Sommelier",
      description: "Cuida da carta de vinhos.",
      parentJobTitleId: null,
      status: "active",
      updatedAt: expect.any(String),
    });

    const { items } = await listJobTitles({ search: "MELI" }, HR);
    expect(items.map((item) => item.id)).toEqual([jobTitle.id]);
  });

  it("recusa nome já usado em todo o SURA (RN-ORG-78 e RN-ORG-81)", async () => {
    await expect(createJobTitle({ name: "recepcionista" }, HR)).rejects.toMatchObject({
      status: 409,
      code: "JOB_TITLE_ALREADY_EXISTS",
    });
  });

  it("recusa nome vazio, setor e cargo superior, que o `JobTitleInput` não aceita", async () => {
    await expect(createJobTitle({ name: " " }, HR)).rejects.toMatchObject({
      details: { field: "name" },
    });
    await expect(createJobTitle({ name: "X", sectorId: "s" }, HR)).rejects.toMatchObject({
      details: { field: "sectorId" },
    });
    await expect(
      createJobTitle({ name: "X", parentJobTitleId: "job-title-reception-manager" }, HR),
    ).rejects.toMatchObject({ status: 400, details: { field: "parentJobTitleId" } });
  });

  it("exige `structures.jobTitles.create`", async () => {
    await expect(createJobTitle({ name: "X" }, MANAGER)).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "structures.jobTitles.create" },
    });
  });
});

describe("getJobTitle e updateJobTitle", () => {
  it("devolve o cargo inativo e 404 para o inexistente", async () => {
    await expect(getJobTitle("job-title-night-auditor", HR)).resolves.toMatchObject({
      status: "inactive",
    });
    await expect(getJobTitle("job-title-x", HR)).rejects.toMatchObject({
      status: 404,
      code: "JOB_TITLE_NOT_FOUND",
    });
  });

  it("salva nome e descrição sem `If-Match`, sem mexer no cargo superior", async () => {
    const { parentJobTitleId } = await getJobTitle("job-title-concierge", HR);
    const updated = await updateJobTitle(
      "job-title-concierge",
      { name: "Concierge Sênior", description: "" },
      HR,
    );

    expect(updated).toMatchObject({ name: "Concierge Sênior", parentJobTitleId });
    expect(updated).not.toHaveProperty("description");
    await expect(getJobTitle("job-title-concierge", HR)).resolves.toMatchObject(updated);
  });

  it("recusa o nome de outro cargo e o cargo superior, que tem rota própria (ADR-030)", async () => {
    await expect(
      updateJobTitle("job-title-concierge", { name: "Recepcionista" }, HR),
    ).rejects.toMatchObject({ status: 409, code: "JOB_TITLE_ALREADY_EXISTS" });
    await expect(
      updateJobTitle(
        "job-title-concierge",
        { name: "Concierge", parentJobTitleId: "job-title-reception-manager" },
        HR,
      ),
    ).rejects.toMatchObject({ status: 400, details: { field: "parentJobTitleId" } });
  });
});

describe("inactivateJobTitle", () => {
  it("inativa o cargo livre, que some do catálogo padrão", async () => {
    const result = await inactivateJobTitle("job-title-it-support", HR);

    expect(result.status).toBe("inactive");
    const { items } = await listJobTitles({ pageSize: 100 }, HR);
    expect(items.some((item) => item.id === "job-title-it-support")).toBe(false);
  });

  // SPEC-007, D12: o mock segue o contrato (TASK-DOC-066); só os ocupantes bloqueiam.
  it("bloqueia só por ocupantes, com `details.effects` presentes mesmo com 0 (cenário 2)", async () => {
    await expect(inactivateJobTitle("job-title-room-attendant", HR)).rejects.toMatchObject({
      status: 409,
      code: "JOB_TITLE_HAS_LINKED_USERS",
      details: {
        linkedUsersCount: 12,
        effects: { pendingInvitationsCount: 1, subordinatesCount: 0 },
      },
    });
    await expect(inactivateJobTitle("job-title-receptionist", HR)).rejects.toMatchObject({
      details: {
        linkedUsersCount: 6,
        effects: { pendingInvitationsCount: 0, subordinatesCount: 0 },
      },
    });
    expect((await getJobTitle("job-title-room-attendant", HR)).status).toBe("active");
  });

  it("com convites e sem ocupantes, inativa e zera os convites (cenário 3)", async () => {
    const { jobTitleUsage } = require("../mocks/job-titles-store");
    expect(jobTitleUsage("job-title-concierge").pendingInvitationsCount).toBe(1);

    const result = await inactivateJobTitle("job-title-concierge", HR);

    expect(result.status).toBe("inactive");
    expect(jobTitleUsage("job-title-concierge").pendingInvitationsCount).toBe(0);
  });

  it("com cargos abaixo, inativa e passa cada um ao cargo superior do inativado (cenário 4)", async () => {
    await inactivateJobTitle("job-title-reception-manager", HR);

    for (const id of ["job-title-receptionist", "job-title-concierge"]) {
      expect((await getJobTitle(id, HR)).parentJobTitleId).toBe("job-title-hotel-manager");
    }
  });

  it("com o inativado no topo, os cargos abaixo passam ao topo (cenário 4)", async () => {
    await inactivateJobTitle("job-title-hotel-manager", HR);

    for (const id of ["job-title-reception-manager", "job-title-kitchen-assistant"]) {
      expect((await getJobTitle(id, HR)).parentJobTitleId).toBeNull();
    }
  });

  it("`JOB_TITLE_HAS_ACTIVE_SUBORDINATES` não existe mais", async () => {
    await expect(inactivateJobTitle("job-title-hotel-manager", HR)).resolves.toMatchObject({
      status: "inactive",
    });
  });

  it("com o Serviço de Usuários fora do ar, 503 e nada muda", async () => {
    const {
      setMockJobTitleUsersServiceAvailable,
    } = require("../mocks/fixtures/job-titles-fixtures");
    setMockJobTitleUsersServiceAvailable(false);
    try {
      await expect(inactivateJobTitle("job-title-concierge", HR)).rejects.toMatchObject({
        status: 503,
        code: "SERVICE_UNAVAILABLE",
      });
      expect((await getJobTitle("job-title-concierge", HR)).status).toBe("active");
    } finally {
      setMockJobTitleUsersServiceAvailable(true);
    }
  });

  it("recusa o já inativo e a falta de permissão", async () => {
    await expect(inactivateJobTitle("job-title-night-auditor", HR)).rejects.toMatchObject({
      code: "JOB_TITLE_ALREADY_INACTIVE",
    });
    await expect(inactivateJobTitle("job-title-it-support", MANAGER)).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "structures.jobTitles.update" },
    });
  });
});
