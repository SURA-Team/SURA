// Telas de cargo com cada tipo de conta (SPEC-007, pedido do João em 2026-12-09):
//
// - contas "antigas": a sessão gravada antes de `User.Roles` existir, sem
//   papéis, que cai nas permissões padrão (`MOCK_DEFAULT_PERMISSIONS`), e as
//   contas por papel, com concessões sem escopo (admin, RH, gestor e
//   colaborador);
// - contas "novas": concessões com escopo da SPEC-020, que só valem com o
//   vínculo da própria pessoa (`GET /users/me`).
//
// E cargos "antigos": com um perfil só (da escolha única de antes da D16) e
// sem `updatedAt` (servidor anterior à SPEC-007).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const Chip = require("@/components/ui/Chip").default;
const JobTitleDataFields = require("@/features/job-titles/components/JobTitleDataFields").default;
const JobTitleRolesCard = require("@/features/job-titles/components/JobTitleRolesCard").default;
const permissionsService = require("@/services/permissions/permissions-service");
const jobTitlesService = require("@/services/job-titles/job-titles-service");
const usersService = require("@/services/users/users-service");
const { resetJobTitles } = require("@/services/mocks/job-titles-store");
const { resetJobTitleRoles } = require("@/services/job-title-roles/job-title-roles-service.mock");
const JobTitlesScreen = require("../../../app/job-titles/index").default;
const NewJobTitleScreen = require("../../../app/job-titles/new").default;
const JobTitleDetailsScreen = require("../../../app/job-titles/[id]/index").default;

const NO_ACCESS = "Você não tem acesso a esta área";
const NO_PERMISSION = "Sem permissão para esta ação";

let renderer;

async function render(Screen, { user = { roles: ["admin"] }, params = {} } = {}) {
  mockSession.user = user;
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await act(async () => {});
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function rolesChips() {
  const card = renderer.root.findAllByType(JobTitleRolesCard)[0];
  return card ? card.findAllByType(Chip).map((chip) => chip.props.label) : null;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  resetJobTitles();
  resetJobTitleRoles();
});

describe("contas antigas: sessão sem papéis (gravada antes de User.Roles)", () => {
  const OLD_SESSION = { id: "user-antigo" };

  it("a lista mostra o acesso negado, sem quebrar", async () => {
    await render(JobTitlesScreen, { user: OLD_SESSION });

    expect(texts()).toContain(NO_ACCESS);
    expect(texts()).not.toContain("Adicionar cargo");
  });

  it("o detalhe mostra o acesso negado, sem card de perfis nem ações", async () => {
    await render(JobTitleDetailsScreen, { user: OLD_SESSION, params: { id: "job-title-concierge" } });

    expect(texts()).toContain(NO_ACCESS);
    expect(texts()).not.toContain("Perfis do cargo");
    expect(texts()).not.toContain("Editar cargo");
  });

  it("o cadastro mostra \"Sem permissão para esta ação\"", async () => {
    await render(NewJobTitleScreen, { user: OLD_SESSION });

    expect(texts()).toContain(NO_PERMISSION);
    expect(renderer.root.findAllByType(JobTitleDataFields)).toHaveLength(0);
  });
});

describe.each([
  ["admin", ["admin"]],
  ["RH", ["hr"]],
])("contas antigas por papel, sem escopo: %s", (_, roles) => {
  it("a lista abre com Adicionar cargo", async () => {
    await render(JobTitlesScreen, { user: { roles } });

    expect(texts()).toContain("Concierge");
    expect(texts()).toContain("Adicionar cargo");
  });

  it("o detalhe tem o card de perfis, o card de ações e Editar cargo", async () => {
    await render(JobTitleDetailsScreen, { user: { roles }, params: { id: "job-title-concierge" } });

    expect(texts()).toEqual(expect.arrayContaining(["Concierge", "Perfis do cargo", "Inativar cargo", "Editar cargo"]));
  });

  it("o cadastro abre com a folha de perfis", async () => {
    await render(NewJobTitleScreen, { user: { roles } });

    expect(renderer.root.findAllByType(JobTitleDataFields)).toHaveLength(1);
    expect(texts()).toContain("Perfis do cargo");
  });
});

describe.each([
  ["gestor", ["manager"]],
  ["colaborador", ["employee"]],
])("contas antigas por papel, sem a leitura de cargos: %s", (_, roles) => {
  it("lista, detalhe e cadastro negam o acesso, sem quebrar", async () => {
    await render(JobTitlesScreen, { user: { roles } });
    expect(texts()).toContain(NO_ACCESS);
    act(() => renderer.unmount());

    await render(JobTitleDetailsScreen, { user: { roles }, params: { id: "job-title-concierge" } });
    expect(texts()).toContain(NO_ACCESS);
    expect(texts()).not.toContain("Perfis do cargo");
    act(() => renderer.unmount());

    await render(NewJobTitleScreen, { user: { roles } });
    expect(texts()).toContain(NO_PERMISSION);
  });
});

describe("contas novas: concessões com escopo (SPEC-020)", () => {
  const SCOPED = [
    { code: "structures.jobTitles.read", scope: "property" },
    { code: "structures.jobTitles.create", scope: "property" },
    { code: "structures.jobTitles.update", scope: "property" },
    { code: "users.roles.read", scope: "property" },
    { code: "users.jobTitleRoles.update", scope: "property" },
  ];

  function grant(grants) {
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue(grants);
  }

  function ownLink() {
    jest.spyOn(usersService, "getMyProfile").mockResolvedValue({
      id: "user-escopo",
      officialLink: {
        property: { id: "property-1", name: "Própria" },
        sector: { id: "sector-1", name: "Recepção" },
        jobTitle: { id: "job-title-receptionist", name: "Recepcionista" },
      },
    });
  }

  // O mock dos serviços de cargo confere a permissão pelos papéis da sessão:
  // a sessão é de admin, e as concessões vêm do `getUserGrants` trocado.
  const SESSION = { id: "user-escopo", roles: ["admin"] };

  it("com o vínculo lido, a lista, o detalhe e o cadastro funcionam como sem escopo", async () => {
    grant(SCOPED);
    ownLink();

    await render(JobTitlesScreen, { user: SESSION });
    expect(texts()).toContain("Concierge");
    expect(texts()).toContain("Adicionar cargo");
    act(() => renderer.unmount());

    await render(JobTitleDetailsScreen, { user: SESSION, params: { id: "job-title-concierge" } });
    expect(texts()).toEqual(expect.arrayContaining(["Perfis do cargo", "Inativar cargo", "Editar cargo"]));
    act(() => renderer.unmount());

    await render(NewJobTitleScreen, { user: SESSION });
    expect(renderer.root.findAllByType(JobTitleDataFields)).toHaveLength(1);
  });

  it("sem conseguir ler o vínculo, a lista mostra o erro com Tentar novamente, e não o acesso negado", async () => {
    grant(SCOPED);
    jest.spyOn(usersService, "getMyProfile").mockRejectedValue(new Error("falhou"));

    await render(JobTitlesScreen, { user: SESSION });

    expect(texts()).toContain("Não foi possível carregar os cargos");
    expect(texts()).not.toContain(NO_ACCESS);
  });

  it("sem conseguir ler o vínculo, o detalhe abre sem ações nem card de perfis, sem quebrar", async () => {
    grant(SCOPED);
    jest.spyOn(usersService, "getMyProfile").mockRejectedValue(new Error("falhou"));

    await render(JobTitleDetailsScreen, { user: SESSION, params: { id: "job-title-concierge" } });

    expect(texts()).toContain("Concierge");
    expect(texts()).not.toContain("Editar cargo");
    expect(texts()).not.toContain("Ações do cargo");
    expect(texts()).not.toContain("Perfis do cargo");
  });

  it("mistura de concessões antigas e novas: as sem escopo valem mesmo sem o vínculo", async () => {
    grant([
      { code: "structures.jobTitles.read" },
      { code: "users.roles.read" },
      { code: "structures.jobTitles.update", scope: "property" },
    ]);
    jest.spyOn(usersService, "getMyProfile").mockRejectedValue(new Error("falhou"));

    await render(JobTitleDetailsScreen, { user: SESSION, params: { id: "job-title-concierge" } });

    expect(texts()).toContain("Perfis do cargo");
    expect(texts()).not.toContain("Editar cargo");
  });
});

describe("cargos antigos nas telas novas", () => {
  it("cargo com um perfil só (da escolha única de antes) mostra um chip", async () => {
    await render(JobTitleDetailsScreen, { params: { id: "job-title-concierge" } });

    expect(rolesChips()).toEqual(["Recepção"]);
  });

  it("cargo sem updatedAt (servidor anterior) abre sem a data e com o resto", async () => {
    const actual = await jobTitlesService.getJobTitle("job-title-concierge", { roles: ["admin"] });
    const { updatedAt: _ignored, ...withoutDate } = actual;
    jest.spyOn(jobTitlesService, "getJobTitle").mockResolvedValue(withoutDate);

    await render(JobTitleDetailsScreen, { params: { id: "job-title-concierge" } });

    expect(texts()).toContain("Concierge");
    expect(texts().some((text) => /^Atualizado em/.test(text))).toBe(false);
    expect(texts()).toContain("Editar cargo");
  });

  it("cargo inativo antigo, sem perfil, abre só com Reativar cargo", async () => {
    await render(JobTitleDetailsScreen, { params: { id: "job-title-night-auditor" } });

    expect(texts()).toEqual(expect.arrayContaining(["Inativo", "Reativar cargo", "Nenhum perfil definido."]));
    expect(texts()).not.toContain("Editar cargo");
  });

  it("a lista com status=all mostra ativos e inativos antigos juntos", async () => {
    await render(JobTitlesScreen);

    const cards = texts();
    expect(cards).toContain("Concierge");
    expect(cards.some((text) => /Mostrando \d+ de \d+ cargos/.test(text))).toBe(true);
  });
});
