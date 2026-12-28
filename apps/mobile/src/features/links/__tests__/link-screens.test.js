// Telas do menu Vínculos sobre o mock de cliente (TASK-ORG-018), pelos
// critérios de aceite da Task e da seção 10 da Especificação de UX/UI — Vínculos.
// A seleção com a barra fixa, as retiradas bloqueadas, o conflito e o cargo
// superior da SPEC-008 estão em link-property-type-sectors.test.js,
// link-sector-job-titles.test.js e link-job-title-parent.test.js.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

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
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const SelectField = require("@/components/ui/SelectField").default;
const {
  ParentJobTitleField,
  ParentJobTitleSheet,
} = require("@/features/links/components/ParentJobTitlePicker");
const LinkCard = require("@/features/links/components/LinkCard").default;
const Icon = require("@/components/ui/Icon").default;
const SkeletonList = require("@/components/ui/SkeletonList").default;
const AppHeader = require("@/components/layout/AppHeader").default;
const {
  getJobTitleRoles,
  getRole,
  resetJobTitleRoles,
} = require("@/services/job-title-roles/job-title-roles-service.mock");
const { resetJobTitles } = require("@/services/mocks/job-titles-store");
const { resetPropertyTypeSectors } = require("@/services/mocks/property-type-sectors-store");
const { resetSectorJobTitles } = require("@/services/mocks/sector-job-titles-store");
const LinksScreen = require("../../../app/links/index").default;
const TypeSectorsScreen = require("../../../app/links/properties/[type]").default;
const SectorJobTitlesScreen = require("../../../app/links/sectors/[id]").default;
const JobTitleScreen = require("../../../app/links/job-titles/[id]").default;
const RolePermissionsScreen = require("../../../app/links/roles/[code]").default;

let renderer;

async function render(Screen, { roles = ["admin"], params = {}, props = {} } = {}) {
  mockSession.user = { id: "user-admin", roles };
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen, props));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function hasButton(label) {
  return renderer.root.findAll(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  ).length > 0;
}

async function pressButton(label) {
  const [button] = renderer.root.findAll(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

function checkbox(name) {
  return renderer.root.find(
    (node) =>
      node.props.accessibilityRole === "checkbox" &&
      node.props.accessibilityLabel === name &&
      typeof node.props.onPress === "function",
  );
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

async function toggle(name) {
  await act(async () => {
    checkbox(name).props.onPress();
  });
}

function select(label) {
  return renderer.root.findAll(
    (node) => node.type === SelectField && node.props.label === label,
  );
}

const ADMIN = { roles: ["admin"] };

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  router.replace.mockClear();
  resetJobTitles();
  resetJobTitleRoles();
  resetPropertyTypeSectors();
  resetSectorJobTitles();
});

describe("menu e tipos de vínculo", () => {
  async function openMenu(permissions) {
    await act(async () => {
      renderer = create(React.createElement(AppHeader, { permissions, user: {} }));
    });
    await pressButton("Abrir menu");
  }

  it("mostra Vínculos só com ao menos uma permissão de vínculo", async () => {
    await openMenu(["users.users.read", "files.files.read"]);
    expect(texts()).not.toContain("Vínculos");
    act(() => renderer.unmount());

    // Só a leitura de perfis não basta: os perfis em Vínculos são do admin.
    await openMenu(["users.roles.read"]);
    expect(texts()).not.toContain("Vínculos");
    act(() => renderer.unmount());

    await openMenu(["structures.jobTitles.read"]);
    expect(texts()).toContain("Vínculos");
  });

  // TASK-ORG-045. O tamanho do ícone é o do menu nos TAR 37.07 e 38.07 (AJUSTE-015).
  it("Vínculos fica abaixo de Estruturas, selecionado e com o ícone de 20 px", async () => {
    await openMenu(["structures.sectors.read", "structures.jobTitles.read", "users.users.read"]);
    const labels = texts();
    const links = renderer.root.find(
      (node) =>
        node.props.accessibilityRole === "button" &&
        node.props.accessibilityState?.selected === true &&
        typeof node.props.onPress === "function",
    );

    expect(labels.indexOf("Vínculos")).toBeGreaterThan(labels.indexOf("Estruturas"));
    expect(labels.indexOf("Vínculos")).toBeLessThan(labels.indexOf("Usuários"));
    expect(links.findByType(Icon).props).toMatchObject({ name: "link", size: 20 });
  });

  // AJUSTE-002; frame 38.07.
  it("cada item do menu tem o ícone do frame", async () => {
    await openMenu([
      "structures.properties.read",
      "structures.sectors.read",
      "structures.jobTitles.read",
      "users.users.read",
      "files.files.read",
      "tasks.tasks.read",
    ]);
    // O último é o mais interno: o próprio item, e não o que o envolve.
    const itemOf = (label) =>
      renderer.root
        .findAll(
          (node) =>
            typeof node.props.onPress === "function" &&
            node.findAll((child) => child.props.children === label).length > 0,
        )
        .at(-1);
    const iconOf = (label) => itemOf(label).findAllByType(Icon)[0].props.name;

    expect(["Tela Inicial", "Estruturas", "Tarefas"].map(iconOf)).toEqual([
      "home",
      "tree-structure",
      "task",
    ]);
    if (!texts().includes("Setores")) {
      await act(async () => itemOf("Estruturas").props.onPress());
    }
    expect(
      ["Propriedades", "Setores", "Cargos", "Vínculos", "Usuários", "Arquivos", "Chat"].map(iconOf),
    ).toEqual(["building", "list", "user", "link", "users", "folder", "thread"]);
    expect(
      renderer.root
        .findAll((node) => node.props.label === "Fechar menu" && node.props.icon)
        .map((node) => node.props.icon),
    ).toEqual(["x"]);
  });

  it("não mostra o tipo Perfis a quem não é admin", async () => {
    await render(LinksScreen, { roles: ["hr"] });

    expect(texts()).toEqual(expect.arrayContaining(["Propriedades", "Setores", "Cargos"]));
    expect(texts()).not.toContain("Perfis");
  });

  it("mostra os quatro tipos ao administrador, com \"Pode editar\" e o aviso de administrador único", async () => {
    await render(LinksScreen);

    expect(texts()).toEqual(
      expect.arrayContaining(["Propriedades", "Setores", "Cargos", "Perfis", "Pode editar"]),
    );
    expect(texts()).not.toContain("Só consulta");
    // O mock tem um só administrador ativo (ADR-030).
    expect(texts()).toContain("Só existe um administrador");
  });

  it("mostra ao gerente só Propriedades e Setores, para consulta e sem o aviso", async () => {
    await render(LinksScreen, { roles: ["manager"] });

    expect(texts()).toEqual(expect.arrayContaining(["Propriedades", "Setores", "Só consulta"]));
    expect(texts()).not.toContain("Cargos");
    expect(texts()).not.toContain("Perfis");
    expect(texts()).not.toContain("Pode editar");
    expect(texts()).not.toContain("Só existe um administrador");
  });

  // TASK-ORG-045; VINC 02 e 02.1 da página REVIEW TELAS.
  function typeCards() {
    return renderer.root.findAllByType(LinkCard).map((card) => ({
      title: card.props.title,
      icon: card.props.icon,
      badge: card.props.badges[0],
      meta: card.props.meta,
    }));
  }

  it("cada cartão de tipo tem o ícone, a descrição, o selo com ícone e a contagem", async () => {
    await render(LinksScreen);
    const cards = typeCards();

    expect(cards.map((card) => [card.title, card.icon])).toEqual([
      ["Propriedades", "building"],
      ["Setores", "list"],
      ["Cargos", "user"],
      ["Perfis", "shield"],
    ]);
    expect(cards.every((card) => card.badge.label === "Pode editar" && card.badge.icon === "pencil")).toBe(
      true,
    );
    expect(cards[0].meta).toBe("2 tipos");
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Setores de cada tipo de propriedade",
        "Cargos de cada setor",
        "Perfis e cargo superior de cada cargo",
        "Permissões de cada perfil",
        "Você vê só os tipos que pode consultar ou editar.",
      ]),
    );
  });

  it("enquanto carrega, mostra cinco cartões e \"Carregando os tipos de vínculo…\"", () => {
    mockSession.user = { id: "user-admin", roles: ["admin"] };
    mockSession.params = {};
    // Sem esperar as promessas: a tela ainda não tem as permissões.
    act(() => {
      renderer = create(React.createElement(LinksScreen));
    });
    const skeleton = renderer.root.findByType(SkeletonList);

    expect(skeleton.props.count).toBe(5);
    expect(skeleton.props.label).toBe("Carregando os tipos de vínculo…");
  });

  it("no acesso parcial, \"Só consulta\" tem o cadeado", async () => {
    await render(LinksScreen, { roles: ["manager"] });
    const cards = typeCards();

    expect(cards.map((card) => card.title)).toEqual(["Propriedades", "Setores"]);
    expect(cards.every((card) => card.badge.label === "Só consulta" && card.badge.icon === "lock")).toBe(
      true,
    );
  });

  it("mostra \"Você não tem acesso a esta área\" sem nenhuma permissão de vínculo", async () => {
    await render(LinksScreen, { roles: ["sem-permissao"] });

    expect(texts()).toContain("Você não tem acesso a esta área");
    expect(texts()).toContain("Peça acesso a um administrador para ver os vínculos.");
  });

  // TASK-ORG-045; VINC 02.3 da página REVIEW TELAS.
  it("na falha ao carregar as permissões, mostra o erro com \"Tentar novamente\", que recarrega os tipos", async () => {
    const permissionsService = require("@/services/permissions/permissions-service");
    const getUserPermissions = jest
      .spyOn(permissionsService, "getUserGrants")
      .mockRejectedValueOnce(new Error("Serviço temporariamente indisponível."));

    try {
      await render(LinksScreen);

      expect(texts()).toEqual(
        expect.arrayContaining([
          "Não foi possível carregar os tipos de vínculo",
          "Confira sua internet e tente novamente.",
        ]),
      );
      expect(renderer.root.findAllByType(LinkCard)).toHaveLength(0);

      await pressButton("Tentar novamente");

      expect(texts()).not.toContain("Não foi possível carregar os tipos de vínculo");
      expect(renderer.root.findAllByType(LinkCard).map((card) => card.props.title)).toEqual([
        "Propriedades",
        "Setores",
        "Cargos",
        "Perfis",
      ]);
    } finally {
      getUserPermissions.mockRestore();
    }
  });
});

// SPEC-020, US4 (FR-021): a falha da consulta do aviso de administrador único
// deixa de ser silenciosa. Desenho decidido pela UX/UI na DEC-019.
describe("aviso de administrador único", () => {
  it("na falha da consulta, mostra o estado de erro, e \"Tentar novamente\" refaz só a consulta", async () => {
    const usersService = require("@/services/users/users-service");
    const listUsers = jest
      .spyOn(usersService, "listUsers")
      .mockRejectedValue(new Error("Serviço temporariamente indisponível."));

    try {
      await render(LinksScreen);

      expect(texts()).toContain("Não foi possível verificar os administradores.");
      expect(texts()).not.toContain("Só existe um administrador");
      expect(hasButton("Tentar novamente")).toBe(true);
      // O resto da tela continua utilizável.
      expect(renderer.root.findAllByType(LinkCard).map((card) => card.props.title)).toEqual([
        "Propriedades",
        "Setores",
        "Cargos",
        "Perfis",
      ]);

      const callsBefore = listUsers.mock.calls.length;
      listUsers.mockRestore();
      const retried = jest.spyOn(usersService, "listUsers");
      await pressButton("Tentar novamente");

      expect(callsBefore).toBeGreaterThan(0);
      expect(retried).toHaveBeenCalledTimes(1);
      expect(retried.mock.calls[0][0]).toEqual(
        expect.objectContaining({ filters: { role: "admin", status: "active" } }),
      );
      expect(texts()).not.toContain("Não foi possível verificar os administradores.");
      // O mock tem um só administrador ativo (ADR-030).
      expect(texts()).toContain("Só existe um administrador");
      retried.mockRestore();
    } finally {
      jest.restoreAllMocks();
    }
  });

  it("com um só administrador ativo, o aviso aparece como hoje, sem o estado de erro", async () => {
    await render(LinksScreen);

    expect(texts()).toContain("Só existe um administrador");
    expect(texts()).not.toContain("Não foi possível verificar os administradores.");
    expect(hasButton("Tentar novamente")).toBe(false);
  });

  it("não consulta os administradores para quem não é admin", async () => {
    const usersService = require("@/services/users/users-service");
    const listUsers = jest.spyOn(usersService, "listUsers");

    try {
      await render(LinksScreen, { roles: ["manager"] });

      expect(listUsers).not.toHaveBeenCalled();
      expect(texts()).not.toContain("Não foi possível verificar os administradores.");
    } finally {
      listUsers.mockRestore();
    }
  });
});

describe("Propriedades → setores do tipo", () => {
  const hotel = { params: { type: "hotel" } };

  it("abre só para consulta a quem não pode editar", async () => {
    await render(TypeSectorsScreen, { ...hotel, roles: ["manager"] });

    expect(texts()).toContain("Setores do tipo");
    expect(checkbox("Recepção").props.accessibilityState.disabled).toBe(true);
    expect(hasButton("Salvar alterações")).toBe(false);
    expect(hasButton("Adicionar setor")).toBe(false);
  });
});

describe("Setores → cargos do setor", () => {
  const reception = { params: { id: "sector-recepcao" } };

  it("abre só para consulta a quem não pode editar", async () => {
    await render(SectorJobTitlesScreen, { ...reception, roles: ["manager"] });

    expect(texts()).toContain("Cargos do setor");
    expect(hasButton("Salvar alterações")).toBe(false);
  });
});

describe("Cargos → perfis e cargo superior", () => {
  it("escolhe um único perfil, sem o admin", async () => {
    await render(JobTitleScreen, { params: { id: "job-title-concierge" } });

    expect(texts()).toContain("Perfil do cargo");
    expect(texts()).not.toContain("Administrador");
    expect(radio("Recepção").props.accessibilityState.checked).toBe(true);

    await chooseRadio("Colaborador");

    expect(radio("Colaborador").props.accessibilityState.checked).toBe(true);
    expect(radio("Recepção").props.accessibilityState.checked).toBe(false);

    await pressButton("Salvar perfil");

    expect(texts()).toContain("O perfil do cargo foi salvo e registrado.");
    await expect(getJobTitleRoles("job-title-concierge", ADMIN)).resolves.toEqual({
      jobTitleId: "job-title-concierge",
      roles: [{ code: "colaborador", name: "Colaborador" }],
    });
  });

  it("pede confirmação antes de deixar com um perfil o cargo que tem vários", async () => {
    const { replaceJobTitleRoles } = require("@/services/job-title-roles/job-title-roles-service");
    // O ADR-030 e o backend aceitam mais de um perfil por cargo.
    await replaceJobTitleRoles(
      "job-title-concierge",
      { roles: ["recepcao", "governanca"] },
      ADMIN,
    );
    await render(JobTitleScreen, { params: { id: "job-title-concierge" } });

    expect(texts()).toContain(
      "Este cargo tem 2 perfis. Ao salvar, ele fica só com o perfil escolhido.",
    );

    await chooseRadio("Colaborador");
    await pressButton("Salvar perfil");

    // Nada foi gravado antes da confirmação.
    expect(texts()).toContain("Trocar os perfis do cargo?");
    await expect(getJobTitleRoles("job-title-concierge", ADMIN)).resolves.toMatchObject({
      roles: [{ code: "recepcao" }, { code: "governanca" }],
    });

    await pressButton("Trocar perfis");

    expect(texts()).toContain("O perfil do cargo foi salvo e registrado.");
    await expect(getJobTitleRoles("job-title-concierge", ADMIN)).resolves.toMatchObject({
      roles: [{ code: "colaborador" }],
    });
  });

  it("não salva o cargo sem perfil", async () => {
    await render(JobTitleScreen, { params: { id: "job-title-reservations-agent" } });

    const [save] = renderer.root.findAll(
      (node) => node.props.label === "Salvar perfil" && "disabled" in node.props,
    );
    expect(save.props.disabled).toBe(true);
  });

  /** As opções da folha "Escolha quem fica acima" (VINC 08.51). */
  async function parentOptionValues() {
    await act(async () => {
      renderer.root.findByType(ParentJobTitleField).props.onPress();
    });
    return renderer.root
      .findByType(ParentJobTitleSheet)
      .props.options.map((option) => option.value);
  }

  it("não oferece o próprio cargo nem os cargos abaixo dele (TASK-ORG-067)", async () => {
    // Gerente Geral > Gerente de Recepção > Recepcionista e Concierge;
    // Gerente Geral > Supervisora de Governança > Camareira;
    // Gerente Geral > Auxiliar de Copa e Técnico de Manutenção.
    await render(JobTitleScreen, { params: { id: "job-title-hotel-manager" } });

    const values = await parentOptionValues();
    expect(values).toContain("");
    expect(values).toContain("job-title-financial-analyst");
    // O próprio cargo.
    expect(values).not.toContain("job-title-hotel-manager");
    // Descendentes diretos.
    expect(values).not.toContain("job-title-reception-manager");
    expect(values).not.toContain("job-title-housekeeping-supervisor");
    expect(values).not.toContain("job-title-kitchen-assistant");
    expect(values).not.toContain("job-title-maintenance-technician");
    // Descendentes indiretos.
    expect(values).not.toContain("job-title-receptionist");
    expect(values).not.toContain("job-title-concierge");
    expect(values).not.toContain("job-title-room-attendant");
  });

  it("oferece o cargo superior atual e os cargos fora da subárvore", async () => {
    await render(JobTitleScreen, { params: { id: "job-title-reception-manager" } });

    const values = await parentOptionValues();
    expect(renderer.root.findByType(ParentJobTitleSheet).props.value).toBe("job-title-hotel-manager");
    expect(values).toEqual(
      expect.arrayContaining(["job-title-hotel-manager", "job-title-housekeeping-supervisor"]),
    );
    expect(values).not.toContain("job-title-reception-manager");
    expect(values).not.toContain("job-title-receptionist");
    expect(values).not.toContain("job-title-concierge");
  });

  it("avisa que o cargo sem perfil não recebe convites", async () => {
    await render(JobTitleScreen, { params: { id: "job-title-reservations-agent" } });

    expect(texts()).toContain(
      "Este cargo ainda não tem perfil e não pode receber convites. Selecione um perfil e salve.",
    );
  });

});

describe("Perfis → permissões do perfil", () => {
  it("mostra o admin sem edição", async () => {
    await render(RolePermissionsScreen, { params: { code: "admin" } });

    expect(texts()).toContain(
      "O perfil Administrador tem todas as permissões do SURA, inclusive as que forem criadas depois. Elas não podem ser editadas.",
    );
    expect(hasButton("Salvar")).toBe(false);
    expect(renderer.root.findAll((node) => node.props.accessibilityRole === "checkbox")).toHaveLength(0);
  });

  it("agrupa por módulo, pela descrição, e só oferece os escopos aceitos", async () => {
    await render(RolePermissionsScreen, { params: { code: "recepcao" } });

    expect(texts()).toEqual(
      expect.arrayContaining(["Estrutura organizacional", "Usuários", "Arquivos", "Consultar usuários."]),
    );
    expect(texts().some((text) => /^users\.|^structures\./.test(text))).toBe(false);

    // O perfil já tem outras permissões com alcance; a de usuários é a única do
    // catálogo com cinco escopos aceitos.
    const scopes = select("Alcance").length;
    await toggle("Consultar usuários.");
    expect(select("Alcance")).toHaveLength(scopes + 1);
    const scope = select("Alcance").find((node) => node.props.options.length === 6);
    expect(scope.props.options.map((option) => option.label)).toEqual([
      "Sem restrição",
      "Só a própria pessoa",
      "A equipe da pessoa",
      "O setor da pessoa",
      "A propriedade da pessoa",
      "As pessoas abaixo dela na gestão",
    ]);

    await act(async () => {
      scope.props.onChange("property");
    });
    await pressButton("Salvar");

    expect(texts()).toContain("Alterações salvas");
    const role = await getRole("recepcao", ADMIN);
    expect(role.permissions).toContainEqual({ code: "users.users.read", scope: "property" });
  });

  it("não oferece o alcance à permissão que só é concedida sem escopo", async () => {
    await render(RolePermissionsScreen, { params: { code: "recepcao" } });
    const scopes = select("Alcance").length;
    await toggle("Cadastrar setores.");

    expect(checkbox("Cadastrar setores.").props.accessibilityState.checked).toBe(true);
    expect(select("Alcance")).toHaveLength(scopes);
  });

  it("mostra o erro de gravação e mantém a seleção quando o serviço falha", async () => {
    await render(RolePermissionsScreen, { params: { code: "governanca" } });
    await toggle("Cadastrar setores.");
    await pressButton("Salvar");

    expect(texts()).toContain(
      "Não foi possível salvar as permissões do perfil. Nada foi alterado. Tente novamente em instantes.",
    );
    expect(checkbox("Cadastrar setores.").props.accessibilityState.checked).toBe(true);
  });

  it("fica só com o admin, mesmo para quem tem as permissões de perfis", async () => {
    await render(RolePermissionsScreen, { params: { code: "recepcao" }, roles: ["hr"] });

    expect(texts()).toContain("Você não tem acesso a esta área");
    expect(renderer.root.findAll((node) => node.props.accessibilityRole === "checkbox")).toHaveLength(0);
  });
});

// SPEC-007, D6: a lista de cargos ganhou "Todas" (`status=all`), mas Vínculos →
// Cargos continua só com os ativos por padrão, sem `status` e sem "Todas".
describe("Vínculos → Cargos: filtro de situação", () => {
  const JobTitlesLinksScreen = require("../../../app/links/job-titles/index").default;
  const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
  const FilterPanel = require("@/components/ui/FilterPanel").default;

  it("abre só com os ativos e sem a opção \"Todas\"", async () => {
    await render(JobTitlesLinksScreen);
    const searchFor = async (value) => {
      await act(async () => {
        renderer.root.findByType(SearchFilterBar).props.onChangeText(value);
      });
      await act(async () => {});
    };

    await searchFor("Recep");
    expect(texts()).toContain("Recepcionista");
    // O único inativo das fixtures não aparece sem `status`.
    await searchFor("Auditor");
    expect(texts()).not.toContain("Auditor Noturno");

    await act(async () => {
      renderer.root.findByType(SearchFilterBar).props.onFilterPress();
    });
    const [statusField] = renderer.root.findByType(FilterPanel).props.fields;
    expect(statusField.options.map((option) => option.label)).not.toContain("Todas");
    expect(statusField.options.map((option) => option.value)).not.toContain("all");
  });
});

// SPEC-007, cenário 8 da história 2 (FR-012): "Adicionar cargo" de Vínculos abre
// o mesmo cadastro, sem campo de setor.
describe("Vínculos → cadastro de cargo", () => {
  const JobTitlesLinksScreen = require("../../../app/links/job-titles/index").default;
  const NewJobTitleScreen = require("../../../app/job-titles/new").default;

  it("Vínculos → Cargos e Vínculos → Setores abrem `/job-titles/new`", async () => {
    await render(JobTitlesLinksScreen);
    await act(async () => {});
    await pressButton("Adicionar cargo");
    expect(router.push).toHaveBeenLastCalledWith("/job-titles/new");

    // Da seleção dos cargos do setor, o cadastro volta a ela com o cargo
    // marcado (`origin=links`; SPEC-008, D6 revista pela DEC-045).
    act(() => renderer.unmount());
    await render(SectorJobTitlesScreen, { params: { id: "sector-recepcao" } });
    await act(async () => {});
    await pressButton("Adicionar cargo");
    expect(router.push).toHaveBeenLastCalledWith({
      pathname: "/job-titles/new",
      params: { origin: "links" },
    });
  });

  it("o cadastro não tem campo de setor", async () => {
    await render(NewJobTitleScreen);
    await act(async () => {});

    // Título do CARG 07.14; só o subtítulo dele fala em setor.
    expect(texts()).toContain("Cadastrar novo cargo");
    expect(
      texts().some(
        (text) => /setor/i.test(text) && !text.startsWith("O cargo não fica preso a um setor"),
      ),
    ).toBe(false);
  });
});

// SPEC-006, D7: Vínculos → Setores continua só com os setores ativos, sem
// "Todas", enquanto a lista de setores passa a abrir em "Todas".
describe("Vínculos → Setores, sem a situação \"Todas\"", () => {
  const sectorsService = require("@/services/sectors/sectors-service");
  const FilterPanel = require("@/components/ui/FilterPanel").default;
  const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
  const LinkSectorsScreen = require("../../../app/links/sectors/index").default;

  it("a primeira chamada não envia `status` e o filtro não oferece \"Todas\"", async () => {
    const list = jest.spyOn(sectorsService, "listSectors");
    await render(LinkSectorsScreen);
    await act(async () => {});

    expect(list.mock.calls[0][0].filters.status).toBe("");
    await act(async () => {
      renderer.root.findByType(SearchFilterBar).props.onFilterPress();
    });
    const status = renderer.root
      .findByType(FilterPanel)
      .props.fields.find((field) => field.key === "status");

    expect(status.options.map((option) => option.label)).toEqual(["Ativas", "Inativas"]);
    list.mockRestore();
  });
});
