// SPEC-008, história de usuário 3: Vínculos → Cargos, lista e cargo superior
// (VINC 05.1, 05.2, 13.1 e 13.2), no modo de mock (ADR-021), pelos cenários de
// aceite do spec.md, pela seção 4 de contracts/regras-do-aplicativo.md e pela
// DEC-033 q3 (bloco de perfis abaixo da "Árvore de cargos").
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(30000);

const mockSession = { user: { id: "user-admin", roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      canGoBack: () => false,
    },
    usePathname: () => "/links",
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) =>
    require("react").createElement(View, { testID: "scroll-area" }, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const PageHeading = require("@/components/ui/PageHeading").default;
const {
  LinkListHeader,
  LinkLoadMore,
} = require("@/features/links/components/LinkListControls");
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const SelectField = require("@/components/ui/SelectField").default;
const LinkCard = require("@/features/links/components/LinkCard").default;
const linkLoaders = require("@/features/links/link-loaders");
const { ApiRequestError } = require("@/services/http/errors");
const jobTitleRolesService = require("@/services/job-title-roles/job-title-roles-service");
const { resetJobTitleRoles } = require("@/services/job-title-roles/job-title-roles-service.mock");
const jobTitlesService = require("@/services/job-titles/job-titles-service");
const {
  findJobTitleRecord,
  resetJobTitles,
  saveJobTitleRecord,
} = require("@/services/mocks/job-titles-store");
const permissionsService = require("@/services/permissions/permissions-service");
const JobTitlesScreen = require("../../../app/links/job-titles/index").default;
const JobTitleScreen = require("../../../app/links/job-titles/[id]").default;

const ADMIN = { roles: ["admin"] };
const concierge = { params: { id: "job-title-concierge" } };
const CYCLE_MESSAGE =
  "Este cargo está abaixo do cargo que você está editando. Escolha um cargo que não esteja abaixo dele.";

let renderer;

async function render(Screen, { roles = ["admin"], params = {} } = {}) {
  mockSession.user = { id: "user-admin", roles };
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(label) {
  return renderer.root.findAllByType(Button).find((node) => node.props.label === label);
}

function hasButton(label) {
  return Boolean(button(label));
}

async function pressButton(label) {
  const [target] = renderer.root.findAll(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await target.props.onPress();
  });
}

function radio(name) {
  return renderer.root.find(
    (node) =>
      node.props.accessibilityRole === "radio" &&
      node.props.accessibilityLabel === name &&
      typeof node.props.onPress === "function",
  );
}

async function chooseRadio(name) {
  await act(async () => {
    radio(name).props.onPress();
  });
}

function parentField() {
  return renderer.root.findAll(
    (node) => node.type === SelectField && node.props.label === "Cargo superior",
  )[0];
}

async function chooseParent(value) {
  await act(async () => {
    parentField().props.onChange(value);
  });
}

function parentOptionValues() {
  return parentField().props.options.map((option) => option.value);
}

function actionBar() {
  return renderer.root.findAll((node) => node.props.testID === "selection-action-bar");
}

function insideScrollArea(label) {
  return renderer.root
    .findAll((node) => node.props.testID === "scroll-area")
    .some((area) => area.findAllByType(Button).some((node) => node.props.label === label));
}

/** Simula as permissões da sessão (os serviços do mock continuam pelos papéis). */
function grantOnly(codes) {
  jest
    .spyOn(permissionsService, "getUserGrants")
    .mockResolvedValue(codes.map((code) => ({ code })));
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  router.push.mockClear();
  router.replace.mockClear();
  resetJobTitles();
  resetJobTitleRoles();
});

describe("cenário 1: lista de cargos (VINC 05.1)", () => {
  it("mostra busca, Filtros, cards com o cargo superior, situação e perfis, \"Mostrar mais\" e \"Adicionar cargo\" fixo", async () => {
    await render(JobTitlesScreen);
    const cards = renderer.root.findAllByType(LinkCard);

    expect(renderer.root.findAllByType(SearchFilterBar)).toHaveLength(1);
    // VINC 05.1: o total com o "Ordenar" acima e o "Mostrar mais" abaixo.
    expect(renderer.root.findAllByType(LinkListHeader)).toHaveLength(1);
    expect(renderer.root.findAllByType(LinkLoadMore)).toHaveLength(1);
    expect(cards.length).toBeGreaterThan(0);
    cards.forEach((card) => {
      expect(card.props.icon).toBe("briefcase");
      expect(card.props.title).toEqual(expect.any(String));
      expect(card.props.lines[0]).toMatch(/^Cargo superior: .+|^Sem cargo superior$/);
      if (card.props.meta) expect(card.props.meta).toMatch(/^\d+ perf(il|is)$/);
      expect(["Ativo", "Inativo"]).toContain(card.props.badges[0].label);
    });
    expect(cards.some((card) => card.props.lines[0] === "Sem cargo superior")).toBe(true);

    // Barra fixa: fora da área de rolagem.
    expect(hasButton("Adicionar cargo")).toBe(true);
    expect(insideScrollArea("Adicionar cargo")).toBe(false);

    await pressButton("Adicionar cargo");
    expect(router.push).toHaveBeenCalledWith("/job-titles/new");
  });

  it("\"Adicionar cargo\" só com todas as permissões do cadastro de cargo (D13)", async () => {
    // O RH não é admin, mas tem as três permissões do cadastro de cargo.
    await render(JobTitlesScreen, { roles: ["hr"] });
    expect(hasButton("Adicionar cargo")).toBe(true);
    act(() => renderer.unmount());

    // Sem `users.jobTitleRoles.update`, o cadastro não grava o perfil: sem botão.
    grantOnly(["structures.jobTitles.read", "structures.jobTitles.create", "users.roles.read"]);
    await render(JobTitlesScreen, { roles: ["hr"] });
    expect(renderer.root.findAllByType(LinkCard).length).toBeGreaterThan(0);
    expect(hasButton("Adicionar cargo")).toBe(false);
  });
});

describe("cenário 2: tela do cargo superior (VINC 05.2)", () => {
  it("abre com o título, o subtítulo, a \"Árvore de cargos\" e o seletor sem o próprio cargo", async () => {
    await render(JobTitleScreen, concierge);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Cargo superior — Concierge",
        "Defina quem fica acima deste cargo.",
        "Árvore de cargos",
        "Quem fica acima deste cargo na árvore de cargos.",
      ]),
    );
    const field = parentField();
    expect(field.props.value).toBe("job-title-reception-manager");
    expect(field.props.options[0]).toEqual({ label: "Sem cargo superior", value: "" });
    // Os cargos de baixo saem das opções (DEC-014): conferido em link-screens.test.js.
    expect(parentOptionValues()).not.toContain("job-title-concierge");
    expect(button("Salvar alterações").props.disabled).toBe(true);
  });
});

describe("cenário 3: salvar o cargo superior", () => {
  it("mostra \"Salvar alterações (1)\" e grava só `parentJobTitleId`, sem os perfis", async () => {
    const updateParent = jest.spyOn(jobTitlesService, "updateJobTitleParent");
    const replaceRoles = jest.spyOn(jobTitleRolesService, "replaceJobTitleRoles");
    const updateJobTitle = jest.spyOn(jobTitlesService, "updateJobTitle");
    await render(JobTitleScreen, concierge);

    await chooseParent("job-title-hotel-manager");

    expect(button("Salvar alterações (1)").props.disabled).toBe(false);
    expect(actionBar().length).toBeGreaterThan(0);

    await pressButton("Salvar alterações (1)");

    expect(updateParent).toHaveBeenCalledTimes(1);
    expect(updateParent).toHaveBeenCalledWith(
      "job-title-concierge",
      { parentJobTitleId: "job-title-hotel-manager" },
      expect.anything(),
    );
    expect(replaceRoles).not.toHaveBeenCalled();
    expect(updateJobTitle).not.toHaveBeenCalled();
    expect(texts()).toContain("O cargo superior foi salvo e registrado.");
    expect(button("Salvar alterações").props.disabled).toBe(true);
    await expect(jobTitlesService.getJobTitle("job-title-concierge", ADMIN)).resolves.toMatchObject({
      parentJobTitleId: "job-title-hotel-manager",
    });
  });

  it("\"Sem cargo superior\" é enviado como `null`", async () => {
    const updateParent = jest.spyOn(jobTitlesService, "updateJobTitleParent");
    await render(JobTitleScreen, concierge);

    await chooseParent("");
    await pressButton("Salvar alterações (1)");

    expect(updateParent).toHaveBeenCalledWith(
      "job-title-concierge",
      { parentJobTitleId: null },
      expect.anything(),
    );
    expect(parentField().props.value).toBe("");
  });

  it("voltar à escolha gravada zera as mudanças", async () => {
    await render(JobTitleScreen, concierge);

    await chooseParent("job-title-hotel-manager");
    expect(hasButton("Salvar alterações (1)")).toBe(true);

    await chooseParent("job-title-reception-manager");
    expect(button("Salvar alterações").props.disabled).toBe(true);
  });
});

describe("cenário 4: ciclo na árvore (VINC 13.1)", () => {
  it("mostra a mensagem no campo, mantém a escolha e desabilita o salvar até outra escolha", async () => {
    // A árvore muda depois que a tela carregou: o Analista Financeiro passa a
    // ficar abaixo do Concierge, mas ainda aparece nas opções.
    await render(JobTitleScreen, concierge);
    await jobTitlesService.updateJobTitleParent(
      "job-title-financial-analyst",
      { parentJobTitleId: "job-title-concierge" },
      ADMIN,
    );

    await chooseParent("job-title-financial-analyst");
    await pressButton("Salvar alterações (1)");

    expect(parentField().props.error).toBe(CYCLE_MESSAGE);
    expect(parentField().props.value).toBe("job-title-financial-analyst");
    expect(parentOptionValues()).toContain("job-title-financial-analyst");
    expect(button("Salvar alterações (1)").props.disabled).toBe(true);
    expect(texts()).not.toContain("O cargo superior foi salvo e registrado.");
    await expect(jobTitlesService.getJobTitle("job-title-concierge", ADMIN)).resolves.toMatchObject({
      parentJobTitleId: "job-title-reception-manager",
    });

    await chooseParent("job-title-hotel-manager");

    expect(parentField().props.error).toBeNull();
    expect(button("Salvar alterações (1)").props.disabled).toBe(false);

    // A recusa vale enquanto a tela estiver aberta.
    await chooseParent("job-title-financial-analyst");
    expect(parentField().props.error).toBe(CYCLE_MESSAGE);
    expect(button("Salvar alterações (1)").props.disabled).toBe(true);
  });

  it("recusa o próprio cargo sem enviar nada", async () => {
    const updateParent = jest.spyOn(jobTitlesService, "updateJobTitleParent");
    await render(JobTitleScreen, concierge);

    await chooseParent("job-title-concierge");
    await pressButton("Salvar alterações (1)");

    expect(parentField().props.error).toBe(
      "Um cargo não pode ficar acima dele mesmo. Escolha outro cargo.",
    );
    expect(button("Salvar alterações (1)").props.disabled).toBe(true);
    expect(updateParent).not.toHaveBeenCalled();
  });
});

describe("cenário 5: cargo escolhido inativo (VINC 13.2)", () => {
  it("mostra a mensagem de cargo inativo no campo e desabilita o salvar", async () => {
    await render(JobTitleScreen, concierge);
    // O cargo é inativado depois que a tela carregou.
    saveJobTitleRecord(findJobTitleRecord("job-title-financial-analyst"), {
      status: jobTitlesService.JOB_TITLE_STATUS.INACTIVE,
    });

    await chooseParent("job-title-financial-analyst");
    await pressButton("Salvar alterações (1)");

    expect(parentField().props.error).toBe("Esse cargo está inativo. Escolha um cargo ativo.");
    expect(parentField().props.value).toBe("job-title-financial-analyst");
    expect(button("Salvar alterações (1)").props.disabled).toBe(true);
  });
});

describe("cenário 6: nenhum cargo disponível (VINC 05.2.2)", () => {
  function onlyGeneralManager() {
    jest
      .spyOn(linkLoaders, "listAllActiveJobTitles")
      .mockResolvedValue([findJobTitleRecord("job-title-hotel-manager")]);
  }

  it("mostra \"Nenhum cargo disponível\" com \"Adicionar cargo\", sem a barra fixa", async () => {
    onlyGeneralManager();
    await render(JobTitleScreen, { params: { id: "job-title-hotel-manager" } });

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhum cargo disponível",
        "Cadastre um cargo para escolher o cargo superior.",
      ]),
    );
    expect(parentField()).toBeUndefined();
    expect(actionBar()).toHaveLength(0);

    await pressButton("Adicionar cargo");
    expect(router.push).toHaveBeenCalledWith("/job-titles/new");
  });

  it("\"Adicionar cargo\" só com todas as permissões do cadastro de cargo (D13)", async () => {
    onlyGeneralManager();
    grantOnly([
      "structures.jobTitles.read",
      "structures.jobTitles.update",
      "structures.jobTitles.create",
    ]);
    await render(JobTitleScreen, { params: { id: "job-title-hotel-manager" } });

    expect(texts()).toContain("Nenhum cargo disponível");
    expect(hasButton("Adicionar cargo")).toBe(false);
  });
});

describe("bloco de perfis preservado (D7 e DEC-033 q3)", () => {
  it("fica abaixo da \"Árvore de cargos\", com \"Cancelar\" e \"Salvar perfil\" próprios, e grava só os perfis", async () => {
    const updateParent = jest.spyOn(jobTitlesService, "updateJobTitleParent");
    const before = await jobTitlesService.getJobTitle("job-title-concierge", ADMIN);
    await render(JobTitleScreen, concierge);

    const all = texts();
    expect(all.indexOf("Árvore de cargos")).toBeLessThan(all.indexOf("Perfil do cargo"));
    // "Salvar perfil" e o "Cancelar" do bloco ficam na área de rolagem, fora da barra fixa.
    const bar = actionBar()[0];
    expect(bar.findAllByType(Button).map((node) => node.props.label)).toEqual(
      expect.not.arrayContaining(["Salvar perfil"]),
    );
    expect(
      renderer.root.findAllByType(Button).filter((node) => node.props.label === "Cancelar"),
    ).toHaveLength(2);

    await chooseRadio("Colaborador");
    // Mudança só nos perfis: a barra do cargo superior continua sem mudanças.
    expect(button("Salvar alterações").props.disabled).toBe(true);
    await pressButton("Salvar perfil");

    expect(texts()).toContain("O perfil do cargo foi salvo e registrado.");
    expect(updateParent).not.toHaveBeenCalled();
    await expect(jobTitlesService.getJobTitle("job-title-concierge", ADMIN)).resolves.toEqual(before);
    const { roles } = await jobTitleRolesService.getJobTitleRoles("job-title-concierge", ADMIN);
    expect(roles.map((role) => role.code)).toEqual(["colaborador"]);
  });

  it("sair com mudança só nos perfis pede o descarte", async () => {
    await render(JobTitleScreen, concierge);
    await chooseRadio("Colaborador");
    await act(async () => {
      renderer.root.findByType(PageHeading).props.onBack();
    });

    expect(texts()).toContain("Descartar alterações?");
    expect(router.replace).not.toHaveBeenCalled();

    await pressButton("Sim, descartar");

    expect(router.replace).toHaveBeenCalledWith("/links/job-titles");
  });

  it("mostra o perfil do cargo só ao admin", async () => {
    // O RH tem as permissões de perfis, mas não o papel `admin`: vê só o cargo
    // superior. O código interno nunca aparece.
    await render(JobTitleScreen, { ...concierge, roles: ["hr"] });

    expect(texts()).not.toContain("Perfil do cargo");
    expect(hasButton("Salvar perfil")).toBe(false);
    expect(hasButton("Salvar alterações")).toBe(true);
    expect(texts().some((text) => /CAR-\d{4}/.test(text))).toBe(false);
  });
});

describe("casos de borda", () => {
  it("sem permissão de leitura: estado \"sem permissão\", com o título mantido", async () => {
    await render(JobTitleScreen, { ...concierge, roles: ["sem-permissao"] });
    expect(texts()).toEqual(
      expect.arrayContaining(["Cargo superior", "Você não tem acesso a esta área"]),
    );
    expect(actionBar()).toHaveLength(0);
    act(() => renderer.unmount());

    await render(JobTitlesScreen, { roles: ["sem-permissao"] });
    expect(texts()).toEqual(expect.arrayContaining(["Cargos", "Você não tem acesso a esta área"]));
    expect(hasButton("Adicionar cargo")).toBe(false);
  });

  it.each([
    ["503", new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" })],
    ["falha de rede", new ApiRequestError("Sem conexão.", { status: 0, code: "NETWORK_ERROR" })],
  ])("erro de carregamento do cargo (%s) com \"Tentar novamente\"", async (_label, error) => {
    jest.spyOn(jobTitlesService, "getJobTitle").mockRejectedValueOnce(error);
    await render(JobTitleScreen, concierge);

    expect(texts()).toContain("Não foi possível carregar o cargo");
    expect(actionBar()).toHaveLength(0);

    await pressButton("Tentar novamente");

    expect(texts()).not.toContain("Não foi possível carregar o cargo");
    expect(texts()).toContain("Cargo superior — Concierge");
  });

  it("erro de carregamento da lista de cargos com \"Tentar novamente\"", async () => {
    jest
      .spyOn(jobTitlesService, "listJobTitles")
      .mockRejectedValueOnce(
        new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" }),
      );
    await render(JobTitlesScreen);

    expect(texts()).toContain("Não foi possível carregar os cargos");

    await pressButton("Tentar novamente");

    expect(renderer.root.findAllByType(LinkCard).length).toBeGreaterThan(0);
  });
});
