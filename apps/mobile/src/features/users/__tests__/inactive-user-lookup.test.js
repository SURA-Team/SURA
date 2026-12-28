// Busca do usuário inativo pelo e-mail recusado no convite (SPEC-016, cenário
// 3.1; research D9).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const { getUserGrants } = require("@/services/permissions/permissions-service");
const usersService = require("@/services/users/users-service");
const { findInactiveUserId } = require("../inactive-user-lookup");

const EMAIL = "fabio.siqueira@redeandrade.com.br";
const READ = { code: "users.users.read" };
const REACTIVATE = { code: "users.users.reactivate" };
const CONTEXT = { roles: ["reativador-completo"], userId: "r" };

const find = (email, grants = [READ, REACTIVATE]) =>
  findInactiveUserId(email, { grants, context: CONTEXT });

let listUsers;
const returnItems = (...items) => listUsers.mockResolvedValueOnce({ items, pagination: {} });

beforeEach(() => {
  listUsers = jest.spyOn(usersService, "listUsers");
});

afterEach(() => jest.restoreAllMocks());

describe("busca do inativo pelo e-mail (cenário 3.1)", () => {
  it("consulta os inativos pelo e-mail, com 10 por página", async () => {
    returnItems({ id: "user-39", email: EMAIL });

    expect(await find(` ${EMAIL.toUpperCase()} `)).toBe("user-39");
    expect(listUsers).toHaveBeenCalledTimes(1);
    expect(listUsers).toHaveBeenCalledWith(
      { filters: { status: "inactive" }, pageSize: 10, search: EMAIL },
      CONTEXT,
    );
  });

  it("só vale o item com o e-mail igual, sem diferenciar maiúsculas", async () => {
    returnItems(
      { id: "parecido", email: `outro.${EMAIL}` },
      { id: "sem-email", maskedEmail: "f***@redeandrade.com.br" },
      { id: "igual", email: "Fabio.Siqueira@RedeAndrade.com.br" },
    );

    expect(await find(EMAIL)).toBe("igual");
  });

  it.each([
    ["nenhum item igual", [{ id: "parecido", email: `outro.${EMAIL}` }]],
    ["item sem `email`", [{ id: "user-39", maskedEmail: "f***@redeandrade.com.br" }]],
    ["nenhum item", []],
  ])("%s: não devolve nada", async (_, items) => {
    returnItems(...items);

    expect(await find(EMAIL)).toBeNull();
  });

  it("a falha da busca não devolve nada nem é rejeitada", async () => {
    listUsers.mockRejectedValueOnce(new Error("indisponível"));

    expect(await find(EMAIL)).toBeNull();
  });

  it.each([
    ["sem `users.users.reactivate`", [READ]],
    ["sem `users.users.read`", [REACTIVATE]],
    ["com `users.users.read` só com escopo", [{ ...READ, scope: "property" }, REACTIVATE]],
    ["com `users.users.reactivate` só com escopo", [READ, { ...REACTIVATE, scope: "sector" }]],
  ])("%s, não consulta", async (_, grants) => {
    expect(await find(EMAIL, grants)).toBeNull();
    expect(listUsers).not.toHaveBeenCalled();
  });

  it.each([
    ["reativador-completo", true],
    ["reativador", false],
    ["leitor", false],
  ])("sobre o mock, `%s`: acha Fábio = %s", async (role, isFound) => {
    const context = { roles: [role], userId: "r" };
    const id = await findInactiveUserId(EMAIL, { grants: await getUserGrants(context), context });

    expect(Boolean(id)).toBe(isFound);
  });
});
