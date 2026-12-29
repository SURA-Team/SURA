// SPEC-008, história de usuário 3: Vínculos → Cargos, lista e cargo superior
// (VINC 08.44 a 08.61), no modo de mock (ADR-021), pelos cenários de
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
const { StyleSheet } = require("react-native");
const { router } = require("expo-router");
const { default: Button, BUTTON_DISABLED_APPEARANCES } = require("@/components/ui/Button");
const BottomSheet = require("@/components/ui/BottomSheet").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const PageHeading = require("@/components/ui/PageHeading").default;
const {
  LinkListHeader,
  LinkLoadMore,
} = require("@/features/links/components/LinkListControls");
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const StateCard = require("@/components/ui/StateCard").default;
const Icon = require("@/components/ui/Icon").default;
const LinkCard = require("@/features/links/components/LinkCard").default;
const LinkSection = require("@/features/links/components/LinkSection").default;
const LinkList = require("@/features/links/components/LinkList").default;
const {
  JobTitleTree,
  ParentJobTitleField,
  ParentJobTitleSheet,
} = require("@/features/links/components/ParentJobTitlePicker");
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
  "Escolha outro cargo. Este já está abaixo do cargo que você está editando.";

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
  return renderer.root.findAllByType(ParentJobTitleField)[0];
}

/** O estilo da caixa do campo, que abre a folha. */
function parentBoxStyle() {
  const [box] = parentField().findAll(
    (node) =>
      node.props.accessibilityLabel === "Cargo superior" && typeof node.props.style === "function",
  );
  return StyleSheet.flatten(box.props.style({ pressed: false }));
}

function sheet() {
  return renderer.root.findAllByType(ParentJobTitleSheet)[0];
}

async function openSheet() {
  await act(async () => {
    parentField().props.onPress();
  });
}

/** Abre a folha, marca a opção e confirma (VINC 08.51). */
async function chooseParent(value) {
  await openSheet();
  const { label } = sheet().props.options.find((option) => option.value === value);
  await chooseRadio(label);
  await pressButton("Confirmar");
}

/** A árvore da tela, com o recuo de cada linha: "1:Gerente de Recepção". */
function treeRows() {
  return renderer.root
    .findByType(JobTitleTree)
    .props.rows.map((row) => `${row.depth}:${row.name}${row.isCurrent ? "*" : ""}`);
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

describe("cenário 1: lista de cargos (VINC 08.44)", () => {
  it("mostra busca, Filtros, cards com o cargo superior, situação e perfis, \"Mostrar mais\" e \"Adicionar cargo\" fixo", async () => {
    await render(JobTitlesScreen);
    const cards = renderer.root.findAllByType(LinkCard);

    expect(renderer.root.findAllByType(SearchFilterBar)).toHaveLength(1);
    // VINC 08.44: o total com o "Ordenar" acima e o "Mostrar mais" abaixo.
    expect(renderer.root.findAllByType(LinkListHeader)).toHaveLength(1);
    expect(renderer.root.findAllByType(LinkLoadMore)).toHaveLength(1);
    expect(cards.length).toBeGreaterThan(0);
    cards.forEach((card) => {
      expect(card.props.icon).toBe("user");
      expect(card.props.variant).toBe("row");
      expect(card.props.title).toEqual(expect.any(String));
      expect(card.props.lines[0]).toMatch(/^Cargo superior: .+|^Sem cargo superior$/);
      if (card.props.meta) expect(card.props.meta).toMatch(/^\d+ perf(il|is)$/);
      expect(["Ativo", "Inativo"]).toContain(card.props.badges[0].label);
    });
    expect(cards.some((card) => card.props.lines[0] === "Sem cargo superior")).toBe(true);

    // "Sem perfil" continua, no lugar da quantidade (AJUSTE-025).
    const withoutRoles = cards.filter((card) => card.props.badges.length > 1);
    expect(withoutRoles.length).toBeGreaterThan(0);
    withoutRoles.forEach((card) => {
      expect(card.props.badges[1].label).toBe("Sem perfil");
      expect(card.props.meta).toBeUndefined();
    });

    // AJUSTE-025: um cartão só, com o topo e a busca do frame.
    expect(renderer.root.findAllByType(LinkList)).toHaveLength(1);
    expect(renderer.root.findByType(LinkList).findAllByType(LinkCard)).toHaveLength(cards.length);
    expect(renderer.root.findByType(PageHeading).props.variant).toBe("frame");
    expect(renderer.root.findByType(SearchFilterBar).props).toMatchObject({
      appearance: "pill",
      variant: "pill",
    });
    // Selo no verde do frame.
    expect(cards.find((card) => card.props.badges[0].label === "Ativo").props.badges[0]).toMatchObject({
      background: "#E7F5EC",
      color: "#1F6B3D",
    });

    // Barra fixa: fora da área de rolagem, com o botão sem o "+".
    expect(hasButton("Adicionar cargo")).toBe(true);
    expect(button("Adicionar cargo").props.iconLeft).toBeUndefined();
    expect(insideScrollArea("Adicionar cargo")).toBe(false);

    await pressButton("Adicionar cargo");
    expect(router.push).toHaveBeenCalledWith("/job-titles/new");
  });

  it("\"Ordenar\" inverte e troca para data (AJUSTE-034)", async () => {
    const listJobTitles = jest.spyOn(jobTitlesService, "listJobTitles");
    const lastSort = () => {
      const [{ page, sortBy, sortOrder }] = listJobTitles.mock.calls.at(-1);
      return { page, sortBy, sortOrder };
    };
    const tapSort = async (label) => {
      const [target] = renderer.root.findAll(
        (node) =>
          node.props.accessibilityLabel === label && typeof node.props.onPress === "function",
      );
      await act(async () => {
        target.props.onPress();
      });
      await act(async () => {});
    };
    await render(JobTitlesScreen);
    expect(texts()).toContain("Ordenar: Nome");
    expect(lastSort()).toEqual({ page: 1, sortBy: "name", sortOrder: "asc" });

    await tapSort("Ordem: Nome, de A a Z");
    expect(lastSort()).toEqual({ page: 1, sortBy: "name", sortOrder: "desc" });

    await tapSort("Ordenar por nome");
    expect(texts()).toContain("Ordenar: Data");
    expect(lastSort()).toEqual({ page: 1, sortBy: "createdAt", sortOrder: "desc" });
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

describe("cenário 1: estados da lista (VINC 08.46 e 08.47)", () => {
  function emptyPage() {
    return { items: [], pagination: { page: 1, pageSize: 10, totalItems: 0, totalPages: 0 } };
  }

  it("no vazio, o botão fica só na barra fixa", async () => {
    jest.spyOn(jobTitlesService, "listJobTitles").mockResolvedValue(emptyPage());
    await render(JobTitlesScreen);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Escolha um cargo para definir o cargo superior.",
        "Nenhum cargo cadastrado ainda",
        "Cadastre um cargo para definir a árvore de cargos.",
      ]),
    );
    expect(hasButton("Adicionar cargo")).toBe(true);
    expect(insideScrollArea("Adicionar cargo")).toBe(false);
  });

  it("sem resultados, cita a busca e mantém a barra fixa", async () => {
    await render(JobTitlesScreen);
    await act(async () => {
      renderer.root.findByType(SearchFilterBar).props.onChangeText("zzz");
    });

    expect(texts()).toEqual(
      expect.arrayContaining(["Nenhum cargo encontrado", "Não encontramos cargos com “zzz”."]),
    );
    expect(renderer.root.findByType(StateCard).props.icon).toBe("search");
    expect(hasButton("Adicionar cargo")).toBe(true);
  });
});

describe("cenário 2: tela do cargo superior (VINC 08.50 e 08.51)", () => {
  it("abre com o título, a árvore, o campo com a ajuda e a nota, sem mudanças", async () => {
    await render(JobTitleScreen, concierge);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Cargo superior — Concierge",
        "Defina quem fica acima deste cargo.",
        "Árvore de cargos",
        "Este cargo",
        "CARGO SUPERIOR",
        "Gerente de Recepção",
        "Quem fica acima deste cargo na árvore de cargos.",
        "Ao salvar, muda só o cargo superior. O nome e os perfis continuam iguais.",
      ]),
    );
    const rows = treeRows();
    const current = rows.findIndex((row) => row.endsWith("Concierge*"));
    expect(rows[current - 1]).toMatch(/:Gerente de Recepção$/);
    expect(button("Salvar alterações").props.disabled).toBe(true);
  });

  it("o topo, o título do cartão, a seta da árvore e o botão desligado são os do frame (AJUSTE-027)", async () => {
    await render(JobTitleScreen, concierge);

    expect(renderer.root.findByType(PageHeading).props.variant).toBe("frame");
    const title = renderer.root
      .findAllByType(LinkSection)[0]
      .find((node) => node.type === "Text" && node.props.children === "Árvore de cargos");
    expect(StyleSheet.flatten(title.props.style)).toMatchObject({ fontSize: 16, color: "#131927" });
    // Uma seta em cada linha abaixo do topo.
    const arrows = renderer.root.findByType(JobTitleTree).findAllByType(Icon);
    expect(arrows).toHaveLength(treeRows().filter((row) => !row.startsWith("0:")).length);
    arrows.forEach((arrow) => expect(arrow.props.name).toBe("arrow-elbow-down-right"));
    expect(button("Salvar alterações").props.disabledAppearance).toBe(
      BUTTON_DISABLED_APPEARANCES.NEUTRAL,
    );
  });

  it("o campo ganha a borda roxa só enquanto a escolha difere da gravada (VINC 08.52)", async () => {
    const unchanged = { borderWidth: 1, borderColor: "#E5E7EA" };
    const changed = { borderWidth: 2, borderColor: "#4A45C0" };
    await render(JobTitleScreen, concierge);
    expect(parentBoxStyle()).toMatchObject(unchanged);

    await chooseParent("job-title-hotel-manager");
    expect(parentBoxStyle()).toMatchObject(changed);

    await chooseParent("job-title-reception-manager");
    expect(parentBoxStyle()).toMatchObject(unchanged);

    await chooseParent("");
    expect(parentBoxStyle()).toMatchObject(changed);
    await pressButton("Salvar alterações (1)");
    expect(parentBoxStyle()).toMatchObject(unchanged);
  });

  it("a folha oferece \"Sem cargo superior\" e não mostra o próprio cargo (DEC-014)", async () => {
    await render(JobTitleScreen, concierge);
    expect(sheet()).toBeUndefined();
    await openSheet();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "ESCOLHA QUEM FICA ACIMA",
        "O próprio cargo e os que estão abaixo dele não aparecem aqui.",
      ]),
    );
    expect(sheet().props.options[0]).toEqual({ label: "Sem cargo superior", value: "" });
    // A folha comum, que fecha pelo "x" simples (VINC 08.51; AJUSTE-027).
    expect(sheet().findAllByType(BottomSheet)).toHaveLength(1);
    expect(sheet().findAllByType(Icon).map((icon) => icon.props.name)).toEqual(["x"]);
    // Os cargos de baixo também saem: conferido em link-screens.test.js.
    expect(sheet().props.options.map((option) => option.value)).not.toContain("job-title-concierge");
    expect(radio("Gerente de Recepção").props.accessibilityState.checked).toBe(true);
  });

  it("fechar a folha sem confirmar mantém a escolha, e confirmar não grava", async () => {
    const updateParent = jest.spyOn(jobTitlesService, "updateJobTitleParent");
    await render(JobTitleScreen, concierge);
    await openSheet();
    await chooseRadio("Gerente Geral");
    const [close] = sheet().findAll(
      (node) =>
        node.props.accessibilityLabel === "Fechar" && typeof node.props.onPress === "function",
    );
    await act(async () => close.props.onPress());

    expect(sheet()).toBeUndefined();
    expect(parentField().props.valueLabel).toBe("Gerente de Recepção");
    expect(button("Salvar alterações").props.disabled).toBe(true);

    await chooseParent("job-title-hotel-manager");

    expect(sheet()).toBeUndefined();
    expect(parentField().props.valueLabel).toBe("Gerente Geral");
    expect(updateParent).not.toHaveBeenCalled();
  });

  it("a árvore segue a escolha em andamento (VINC 08.52 e 08.53)", async () => {
    await render(JobTitleScreen, concierge);
    await chooseParent("");

    expect(treeRows()[0]).toBe("0:Concierge*");
    expect(parentField().props.valueLabel).toBe("Sem cargo superior");
  });

  it("só ver: mostra a árvore e o valor, sem a folha nem a barra", async () => {
    grantOnly(["structures.jobTitles.read"]);
    await render(JobTitleScreen, { ...concierge, roles: ["hr"] });

    expect(parentField().props.onPress).toBeUndefined();
    expect(parentField().props.valueLabel).toBe("Gerente de Recepção");
    expect(treeRows().some((row) => row.endsWith("Concierge*"))).toBe(true);
    expect(actionBar()).toHaveLength(0);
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
    expect(texts()).toContain("Alterações salvas.");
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
    expect(parentField().props.valueLabel).toBe("Sem cargo superior");
  });

  it("voltar à escolha gravada zera as mudanças", async () => {
    await render(JobTitleScreen, concierge);

    await chooseParent("job-title-hotel-manager");
    expect(hasButton("Salvar alterações (1)")).toBe(true);

    await chooseParent("job-title-reception-manager");
    expect(button("Salvar alterações").props.disabled).toBe(true);
  });
});

describe("cenário 4: ciclo na árvore (VINC 08.55)", () => {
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
    // O vermelho do erro prevalece sobre o roxo da escolha alterada.
    expect(parentBoxStyle().borderColor).toBe("#D93E39");
    expect(parentField().props.valueLabel).toBe("Analista Financeiro");
    expect(button("Salvar alterações (1)").props.disabled).toBe(true);
    expect(texts()).not.toContain("Alterações salvas.");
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

    // A folha não oferece o próprio cargo: a conferência cobre a lista desatualizada.
    await openSheet();
    await act(async () => sheet().props.onConfirm("job-title-concierge"));
    await pressButton("Salvar alterações (1)");

    expect(parentField().props.error).toBe(
      "Um cargo não pode ficar acima dele mesmo. Escolha outro cargo.",
    );
    expect(button("Salvar alterações (1)").props.disabled).toBe(true);
    expect(updateParent).not.toHaveBeenCalled();
  });
});

describe("cenário 5: cargo escolhido inativo (VINC 08.56)", () => {
  it("mostra a mensagem de cargo inativo no campo e desabilita o salvar", async () => {
    await render(JobTitleScreen, concierge);
    // O cargo é inativado depois que a tela carregou.
    saveJobTitleRecord(findJobTitleRecord("job-title-financial-analyst"), {
      status: jobTitlesService.JOB_TITLE_STATUS.INACTIVE,
    });

    await chooseParent("job-title-financial-analyst");
    await pressButton("Salvar alterações (1)");

    expect(parentField().props.error).toBe("Este cargo foi inativado. Escolha outro cargo.");
    expect(parentField().props.valueLabel).toBe("Analista Financeiro");
    expect(button("Salvar alterações (1)").props.disabled).toBe(true);
  });
});

describe("cenário 6: nenhum cargo disponível (VINC 08.57)", () => {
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
        "Não há outro cargo ativo para ficar acima deste. Cadastre um cargo ou deixe este no topo.",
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

    expect(texts()).toContain("Não foi possível carregar a árvore de cargos");
    expect(actionBar()).toHaveLength(0);

    await pressButton("Tentar novamente");

    expect(texts()).not.toContain("Não foi possível carregar a árvore de cargos");
    expect(texts()).toContain("Cargo superior — Concierge");
  });

  it.each([
    ["sem internet (VINC 08.61)", 0, "NETWORK_ERROR", "Sem internet. Sua escolha continua aqui e pode ser salva quando a internet voltar."],
    ["503", 503, "SERVICE_UNAVAILABLE", "Serviço indisponível"],
  ])("%s na gravação: a escolha continua e \"Tentar novamente\" grava", async (_label, status, code, message) => {
    jest
      .spyOn(jobTitlesService, "updateJobTitleParent")
      .mockRejectedValueOnce(new ApiRequestError("x", { status, code }));
    await render(JobTitleScreen, concierge);
    await chooseParent("job-title-hotel-manager");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain(message);
    expect(parentField().props.valueLabel).toBe("Gerente Geral");

    await act(async () => {
      await renderer.root
        .findAllByType(InlineAlert)
        .find((node) => node.props.action)
        .props.action.onPress();
    });

    expect(texts()).not.toContain(message);
    expect(texts()).toContain("Alterações salvas.");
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
