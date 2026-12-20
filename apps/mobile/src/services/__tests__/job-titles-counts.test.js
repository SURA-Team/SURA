// Números de cargos no mock de cliente (SPEC-011): indicadores, "N vinculados",
// propriedades e a prévia de colaboradores.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const { ROLES } = require("../permissions/roles");
const mock = require("../job-titles/job-titles-service.mock");
const { setMockJobTitleUsersServiceAvailable } = require("../mocks/fixtures/job-titles-fixtures");

const HR = { roles: [ROLES.HR] };

afterEach(() => setMockJobTitleUsersServiceAvailable(true));

describe("números de cargos (mock, SPEC-011)", () => {
  it("soma os indicadores sobre o resultado inteiro, e não só a página", async () => {
    const all = await mock.listJobTitles({ pageSize: 100, status: "all" }, HR);
    const firstPage = await mock.listJobTitles({ pageSize: 2, status: "all" }, HR);

    expect(firstPage.indicators).toEqual(all.indicators);
    expect(all.indicators.totalCount).toBe(all.items.length);
    expect(all.indicators.collaboratorsCount).toBe(
      all.items.reduce((sum, item) => sum + item.collaboratorsCount, 0),
    );
  });

  it("traz propriedades e a prévia no detalhe", async () => {
    const detail = await mock.getJobTitle("job-title-receptionist", HR);

    expect(detail.collaboratorsCount).toBe(6);
    expect(detail.propertiesCount).toBe(3);
    expect(detail.linkedUsers.totalCount).toBe(6);
    expect(detail.linkedUsers.items).toHaveLength(3);
  });

  it("com Usuários fora, os números são nulos, nunca zero", async () => {
    setMockJobTitleUsersServiceAvailable(false);

    const list = await mock.listJobTitles({ pageSize: 100 }, HR);
    const detail = await mock.getJobTitle("job-title-receptionist", HR);

    expect(list.indicators.collaboratorsCount).toBeNull();
    expect(list.indicators.totalCount).toBeGreaterThan(0);
    expect(list.items.every((item) => item.collaboratorsCount === null)).toBe(true);
    expect(detail.propertiesCount).toBeNull();
    expect(detail.linkedUsers).toBeNull();
  });
});
