// SPEC-008, história de usuário 2: Vínculos → Setores, lista e cargos do setor
// (VINC 08.23 a 08.43), no modo de mock (ADR-021), pelos
// cenários de aceite do spec.md e pela seção 3 de
// contracts/regras-do-aplicativo.md.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(30000);

const mockSession = { user: { id: "user-admin", roles: ["admin"] }, params: {} };
// O último efeito de foco, para simular a volta do cadastro de cargo.
const mockFocus = { effect: null };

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
    useFocusEffect: (effect) => {
      mockFocus.effect = effect;
      useEffect(effect, [effect]);
    },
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
const AppModal = require("@/components/ui/AppModal").default;
const Button = require("@/components/ui/Button").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const {
  LinkListHeader,
  LinkLoadMore,
} = require("@/features/links/components/LinkListControls");
const PageHeading = require("@/components/ui/PageHeading").default;
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const StateCard = require("@/components/ui/StateCard").default;
const LinkCard = require("@/features/links/components/LinkCard").default;
const LinkList = require("@/features/links/components/LinkList").default;
const { ApiRequestError } = require("@/services/http/errors");
const permissionsService = require("@/services/permissions/permissions-service");
const { resetSectorJobTitles } = require("@/services/mocks/sector-job-titles-store");
const sectorsService = require("@/services/sectors/sectors-service");
const { getSectorJobTitles, replaceSectorJobTitles } = sectorsService;
const jobTitlesService = require("@/services/job-titles/job-titles-service");
const {
  HANDOFF_KINDS,
  offerItemHandoff,
  resetItemHandoff,
} = require("@/features/links/item-handoff");
const SectorsScreen = require("../../../app/links/sectors/index").default;
const SectorJobTitlesScreen = require("../../../app/links/sectors/[id]").default;

const ADMIN_ROLES = ["admin"];
const reception = { params: { id: "sector-recepcao" } };

let renderer;

async function render(Screen, { roles = ADMIN_ROLES, params = {} } = {}) {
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

async function tapSort(accessibilityLabel) {
  const [target] = renderer.root.findAll(
    (node) =>
      node.props.accessibilityLabel === accessibilityLabel &&
      typeof node.props.onPress === "function",
  );
  await act(async () => {
    target.props.onPress();
  });
  await act(async () => {});
}

function checkbox(name) {
  return renderer.root.find(
    (node) =>
      node.props.accessibilityRole === "checkbox" &&
      // O selo da linha mudada entra no rótulo: "Concierge, Retirado" (FR-021).
      node.props.accessibilityLabel.split(", ")[0] === name &&
      typeof node.props.onPress === "function",
  );
}

function checkboxes() {
  return renderer.root.findAll(
    (node) => node.props.accessibilityRole === "checkbox" && typeof node.props.onPress === "function",
  );
}

async function toggle(name) {
  await act(async () => {
    checkbox(name).props.onPress();
  });
}

/** Ação por rótulo, seja `Button` ou link de texto, como "+ Adicionar cargo". */
function hasAction(label) {
  return (
    renderer.root.findAll(
      (node) => node.props.label === label && typeof node.props.onPress === "function",
    ).length > 0
  );
}

/** "Tentar novamente" do aviso de falha na gravação. */
async function retrySave() {
  await act(async () => {
    await renderer.root
      .findAllByType(InlineAlert)
      .find((node) => node.props.action)
      .props.action.onPress();
  });
}

/** Simula as permissões da sessão (os serviços do mock continuam pelos papéis). */
function grantOnly(codes) {
  jest
    .spyOn(permissionsService, "getUserGrants")
    .mockResolvedValue(codes.map((code) => ({ code })));
}

function insideScrollArea(label) {
  return renderer.root
    .findAll((node) => node.props.testID === "scroll-area")
    .some((area) => area.findAllByType(Button).some((node) => node.props.label === label));
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  router.push.mockClear();
  router.replace.mockClear();
  resetSectorJobTitles();
  resetItemHandoff();
});

describe("cenário 1: lista de setores (VINC 08.23)", () => {
  it("mostra busca, Filtros, cards com tipos, situação e cargos, \"Mostrar mais\" e \"Adicionar setor\" fixo", async () => {
    await render(SectorsScreen);
    const cards = renderer.root.findAllByType(LinkCard);

    expect(renderer.root.findAllByType(SearchFilterBar)).toHaveLength(1);
    // VINC 08.23: o total com o "Ordenar" acima e o "Mostrar mais" abaixo.
    expect(renderer.root.findAllByType(LinkListHeader)).toHaveLength(1);
    expect(renderer.root.findAllByType(LinkLoadMore)).toHaveLength(1);
    expect(cards.length).toBeGreaterThan(0);
    // Cada linha: ícone, nome, situação, tipos de propriedade e quantidade de
    // cargos.
    cards.forEach((card) => {
      expect(card.props.icon).toBe("list");
      expect(card.props.variant).toBe("row");
      expect(card.props.title).toEqual(expect.any(String));
      expect(card.props.lines[0]).toMatch(/^Setor do tipo |^Sem tipo/);
      expect(card.props.meta).toMatch(/^\d+ cargos?$/);
      expect(["Ativo", "Inativo"]).toContain(card.props.badges[0].label);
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
    expect(hasButton("Adicionar setor")).toBe(true);
    expect(button("Adicionar setor").props.iconLeft).toBeUndefined();
    expect(insideScrollArea("Adicionar setor")).toBe(false);

    await pressButton("Adicionar setor");
    expect(router.push).toHaveBeenCalledWith("/sectors/new");
  });

  it("\"Mostrar mais\" acrescenta os dez seguintes, e \"Ordenar\" inverte e troca para data (AJUSTE-034)", async () => {
    await render(SectorsScreen);
    const firstNames = renderer.root.findAllByType(LinkCard).map((card) => card.props.title);

    expect(firstNames).toHaveLength(10);
    expect(texts()).toContain("Mostrando 10 de 20 setores");

    await pressButton("Mostrar mais 10");
    const names = renderer.root.findAllByType(LinkCard).map((card) => card.props.title);
    expect(names).toHaveLength(20);
    expect(names.slice(0, 10)).toEqual(firstNames);

    await tapSort("Ordem: Nome, de A a Z");
    const reversed = renderer.root.findAllByType(LinkCard).map((card) => card.props.title);
    // Ordem nova volta à primeira página, de Z a A.
    expect(reversed).toHaveLength(10);
    expect(reversed[0].localeCompare(reversed[9], "pt-BR")).toBeGreaterThan(0);

    const listSectors = jest.spyOn(sectorsService, "listSectors");
    await tapSort("Ordenar por nome");
    expect(texts()).toContain("Ordenar: Data");
    expect(listSectors).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, sortBy: "createdAt", sortOrder: "desc" }),
    );
  });

  it("não mostra \"Adicionar setor\" a quem não pode cadastrar nem sem permissão de leitura", async () => {
    await render(SectorsScreen, { roles: ["manager"] });
    expect(hasButton("Adicionar setor")).toBe(false);
    act(() => renderer.unmount());

    await render(SectorsScreen, { roles: ["sem-permissao"] });
    expect(texts()).toEqual(expect.arrayContaining(["Setores", "Você não tem acesso a esta área"]));
    expect(hasButton("Adicionar setor")).toBe(false);
  });

  it("no vazio (VINC 08.25), o botão fica só na barra fixa", async () => {
    jest.spyOn(sectorsService, "listSectors").mockResolvedValue({
      items: [],
      pagination: { page: 1, pageSize: 10, totalItems: 0, totalPages: 0 },
    });
    await render(SectorsScreen);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhum setor cadastrado ainda",
        "Cadastre um setor para escolher os cargos dele.",
      ]),
    );
    expect(
      renderer.root.findAllByType(Button).filter((node) => node.props.label === "Adicionar setor"),
    ).toHaveLength(1);
    expect(insideScrollArea("Adicionar setor")).toBe(false);
    expect(renderer.root.findByType(StateCard).props.icon).toBe("list");
  });
});

describe("cenário 2: sem resultados (VINC 08.26)", () => {
  it("mostra \"Limpar busca\", que limpa a busca", async () => {
    await render(SectorsScreen);
    await act(async () => {
      renderer.root.findByType(SearchFilterBar).props.onChangeText("zzz");
    });

    expect(texts()).toEqual(
      expect.arrayContaining(["Nenhum setor encontrado", "Nenhum setor corresponde a “zzz”."]),
    );
    expect(renderer.root.findByType(StateCard).props.icon).toBe("search");
    expect(hasButton("Adicionar setor")).toBe(true);

    await pressButton("Limpar busca");

    expect(texts()).not.toContain("Nenhum setor encontrado");
    expect(renderer.root.findByType(SearchFilterBar).props.value).toBe("");
    expect(renderer.root.findAllByType(LinkCard).length).toBeGreaterThan(0);
  });
});

describe("cenário 3: seleção \"Cargos do setor\" (VINC 08.29 a 08.32 e 08.39)", () => {
  it("conta as mudanças, salva com \"Alterações salvas.\" e volta a desabilitar", async () => {
    await render(SectorJobTitlesScreen, reception);

    expect(renderer.root.findByType(PageHeading).props.variant).toBe("frame");
    expect(texts().some((text) => /^\d+ de \d+ selecionados?$/.test(text))).toBe(true);
    expect(button("Salvar alterações").props.disabled).toBe(true);

    await toggle("Analista Financeiro");
    expect(button("Salvar alterações (1)").props.disabled).toBe(false);

    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain("Alterações salvas.");
    expect(button("Salvar alterações").props.disabled).toBe(true);
    const after = await getSectorJobTitles("sector-recepcao");
    expect(after.jobTitles.map((jobTitle) => jobTitle.id)).toContain("job-title-financial-analyst");
  });

  it("com mudanças, \"Cancelar\" pede \"Sim, descartar\"; sem mudanças, sai sem perguntar", async () => {
    await render(SectorJobTitlesScreen, reception);
    await toggle("Analista Financeiro");
    await pressButton("Cancelar");

    expect(texts()).toContain("Descartar alterações?");
    await pressButton("Sim, descartar");
    expect(router.replace).toHaveBeenCalledWith("/links/sectors");

    router.replace.mockClear();
    act(() => renderer.unmount());
    await render(SectorJobTitlesScreen, reception);
    await pressButton("Cancelar");

    expect(texts()).not.toContain("Descartar alterações?");
    expect(router.replace).toHaveBeenCalledWith("/links/sectors");
  });
});

describe("cenário 8: todos os cargos ativos e o cargo novo (FR-018)", () => {
  it("oferece todos os cargos ativos, com os do setor marcados, mesmo o que ficou inativo", async () => {
    const current = await getSectorJobTitles("sector-recepcao");
    const { items } = await jobTitlesService.listJobTitles({ pageSize: 100 }, { roles: ADMIN_ROLES });
    await render(SectorJobTitlesScreen, reception);

    expect(checkboxes().map((node) => node.props.accessibilityLabel).sort()).toEqual(
      [...new Set([...items, ...current.jobTitles].map((jobTitle) => jobTitle.name))].sort(),
    );
    expect(
      checkboxes()
        .filter((node) => node.props.accessibilityState.checked)
        .map((node) => node.props.accessibilityLabel)
        .sort(),
    ).toEqual(current.jobTitles.map((jobTitle) => jobTitle.name).sort());
  });

  it("as linhas mudadas mostram \"Adicionado\" e \"Retirado\" (FR-021)", async () => {
    await render(SectorJobTitlesScreen, reception);
    await toggle("Analista Financeiro");
    await toggle("Concierge");

    expect(checkbox("Analista Financeiro").props.accessibilityLabel).toBe("Analista Financeiro, Adicionado");
    expect(checkbox("Concierge").props.accessibilityLabel).toBe("Concierge, Retirado");
  });

  it("\"+ Adicionar cargo\" abre o cadastro, e o cargo novo volta marcado, sem gravar", async () => {
    const { items } = await jobTitlesService.listJobTitles({ pageSize: 100 }, { roles: ADMIN_ROLES });
    const replace = jest.spyOn(sectorsService, "replaceSectorJobTitles");
    const created = { id: "job-title-novo", name: "Cargo Novo" };
    await render(SectorJobTitlesScreen, reception);
    await toggle("Concierge");
    await pressButton("Adicionar cargo");

    expect(router.push).toHaveBeenCalledWith({ pathname: "/job-titles/new", params: { origin: "links" } });

    offerItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE, created);
    jest.spyOn(jobTitlesService, "listJobTitles").mockResolvedValue({
      items: [...items, { ...created, status: "active" }],
      pagination: { page: 1, pageSize: 100, totalItems: items.length + 1, totalPages: 1 },
    });
    await act(async () => {
      mockFocus.effect();
    });

    expect(checkbox("Cargo Novo").props).toMatchObject({
      accessibilityLabel: "Cargo Novo, Adicionado, Novo",
      accessibilityState: { checked: true },
    });
    expect(checkbox("Concierge").props.accessibilityState.checked).toBe(false);
    expect(hasButton("Salvar alterações (2)")).toBe(true);
    expect(texts()).toContain("Cargo cadastrado e marcado. Salve para aplicar.");
    expect(replace).not.toHaveBeenCalled();
  });

  it("sem nenhum cargo ativo, oferece o cadastro (VINC 08.36)", async () => {
    jest
      .spyOn(sectorsService, "getSectorJobTitles")
      .mockResolvedValueOnce({ jobTitles: [], etag: "\"v0\"" });
    jest.spyOn(jobTitlesService, "listJobTitles").mockResolvedValueOnce({
      items: [],
      pagination: { page: 1, pageSize: 100, totalItems: 0, totalPages: 0 },
    });
    await render(SectorJobTitlesScreen, reception);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhum cargo ativo no catálogo",
        "Cadastre um cargo para incluí-lo neste setor.",
      ]),
    );
    expect(hasAction("Adicionar cargo")).toBe(true);
    expect(button("Salvar alterações").props.disabled).toBe(true);
  });
});

describe("cenário 4: lista vazia (VINC 08.31; FR-022)", () => {
  it("desmarcar todos pede a confirmação, e só \"Salvar mesmo assim\" envia `jobTitleIds: []`", async () => {
    const quality = await getSectorJobTitles("sector-qualidade");
    await replaceSectorJobTitles(
      "sector-qualidade",
      { jobTitleIds: ["job-title-hr-analyst", "job-title-it-support"] },
      { etag: quality.etag, roles: ADMIN_ROLES },
    );
    const replace = jest.spyOn(sectorsService, "replaceSectorJobTitles");
    await render(SectorJobTitlesScreen, { params: { id: "sector-qualidade" } });
    await toggle("Analista de Recursos Humanos");
    await toggle("Analista de Suporte");
    await pressButton("Salvar alterações (2)");
    // A retirada pede a própria confirmação antes (VINC 10.05; SPEC-010).
    await pressButton("Sim, retirar e salvar");

    expect(texts()).toEqual(
      expect.arrayContaining(["O setor vai ficar sem cargos", "Tudo bem, isso é permitido."]),
    );
    expect(replace).not.toHaveBeenCalled();

    await pressButton("Voltar");
    expect(renderer.root.findByType(AppModal).props.visible).toBe(false);
    expect(replace).not.toHaveBeenCalled();
    expect(hasButton("Salvar alterações (2)")).toBe(true);

    await pressButton("Salvar alterações (2)");
    await pressButton("Sim, retirar e salvar");
    await pressButton("Salvar mesmo assim");

    expect(replace).toHaveBeenCalledWith(
      "sector-qualidade",
      { jobTitleIds: [] },
      expect.objectContaining({ etag: expect.any(String) }),
    );
    expect(texts()).toContain("Alterações salvas.");
  });
});

describe("cenário 5: retirada de cargo, com a consulta prévia (VINC 10.04 a 10.07)", () => {
  it("mostra o cargo com as pessoas ativas e só \"Entendi\", sem mudar a lista", async () => {
    const before = await getSectorJobTitles("sector-recepcao");
    await render(SectorJobTitlesScreen, reception);
    await toggle("Recepcionista");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não é possível retirar o cargo",
        "Estes cargos têm pessoas ativas no setor Recepção. Transfira as pessoas antes de retirar. Nada foi alterado.",
        "6 pessoas ativas",
      ]),
    );
    // VINC 10.06: bloqueia antes da confirmação e não cita convites.
    expect(hasButton("Sim, retirar e salvar")).toBe(false);
    expect(texts().some((text) => /convite/i.test(text))).toBe(false);
    expect(hasButton("Entendi")).toBe(true);
    // Só "Entendi" (DEC-033 q5).
    expect(hasAction("Ver colaboradores")).toBe(false);
    await expect(getSectorJobTitles("sector-recepcao")).resolves.toEqual(before);
  });

  it("recusa na gravação com vários cargos: uma linha por cargo", async () => {
    jest.spyOn(sectorsService, "getSectorJobTitlesRemovalImpact").mockResolvedValue({
      blocked: false,
      code: null,
      details: { jobTitles: [], effects: { pendingInvitationsCount: 0 } },
    });
    jest.spyOn(sectorsService, "replaceSectorJobTitles").mockRejectedValueOnce(
      new ApiRequestError("O cargo possui ocupantes no setor.", {
        status: 409,
        code: "JOB_TITLE_HAS_LINKED_USERS",
        details: {
          jobTitles: [
            { id: "job-title-receptionist", name: "Recepcionista", linkedUsersCount: 6 },
            { id: "job-title-concierge", name: "Concierge", linkedUsersCount: 1 },
          ],
          effects: { pendingInvitationsCount: 3 },
        },
      }),
    );
    await render(SectorJobTitlesScreen, reception);
    await toggle("Recepcionista");
    await toggle("Concierge");
    await pressButton("Salvar alterações (2)");
    await pressButton("Sim, retirar e salvar");

    expect(texts()).toEqual(
      expect.arrayContaining(["Não é possível retirar os cargos", "6 pessoas ativas", "1 pessoa ativa"]),
    );
  });

  it("retirada só com convites: a confirmação mostra a quantidade (VINC 10.04) e o sucesso, os cancelados (VINC 10.07)", async () => {
    const replace = jest.spyOn(sectorsService, "replaceSectorJobTitles");
    await render(SectorJobTitlesScreen, reception);
    await toggle("Concierge");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Retirar cargos do setor?",
        "Concierge sai do setor Recepção. O cargo continua ativo nos outros setores.",
        "1 convite pendente será cancelado.",
      ]),
    );
    expect(texts().join(" ")).not.toMatch(/avisad/i);
    expect(replace).not.toHaveBeenCalled();

    await pressButton("Sim, retirar e salvar");

    expect(texts()).toContain("Alterações salvas. 1 convite pendente foi cancelado.");
    const after = await getSectorJobTitles("sector-recepcao");
    expect(after.jobTitles.map((jobTitle) => jobTitle.id)).not.toContain("job-title-concierge");
  });

  it("sem convites, a confirmação não tem a linha dos convites (VINC 10.05)", async () => {
    jest.spyOn(sectorsService, "getSectorJobTitlesRemovalImpact").mockResolvedValue({
      blocked: false,
      code: null,
      details: { jobTitles: [], effects: { pendingInvitationsCount: 0 } },
    });
    await render(SectorJobTitlesScreen, reception);
    await toggle("Recepcionista");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain("Retirar cargos do setor?");
    expect(texts().some((text) => /convite/i.test(text))).toBe(false);
  });
});

describe("cenário 6: conflito (VINC 08.40)", () => {
  it("avisa com \"Atualizar e revisar\" e não sobrescreve", async () => {
    const before = await getSectorJobTitles("sector-recepcao");
    await render(SectorJobTitlesScreen, reception);
    await replaceSectorJobTitles(
      "sector-recepcao",
      { jobTitleIds: [...before.jobTitles.map((jobTitle) => jobTitle.id), "job-title-it-support"] },
      { etag: before.etag, roles: ADMIN_ROLES },
    );

    await toggle("Analista Financeiro");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Esta lista foi alterada",
        "Outra pessoa mudou os cargos do setor enquanto você editava. Atualize a tela para ver como está agora.",
      ]),
    );
    expect(hasButton("Atualizar e revisar")).toBe(true);
    const current = await getSectorJobTitles("sector-recepcao");
    expect(current.jobTitles.map((jobTitle) => jobTitle.id)).not.toContain("job-title-financial-analyst");

    await pressButton("Atualizar e revisar");

    expect(checkbox("Analista de Suporte").props.accessibilityState.checked).toBe(true);
    expect(hasButton("Salvar alterações")).toBe(true);
  });
});

describe("cenário 7: setor inativo (VINC 08.42)", () => {
  it("mostra o pop-up do setor inativo e nada muda", async () => {
    const before = await getSectorJobTitles("sector-marketing");
    await render(SectorJobTitlesScreen, { params: { id: "sector-marketing" } });
    await toggle("Analista Financeiro");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Este setor está inativo",
        "Não é possível mudar os cargos de um setor inativo. Reative o setor para editar. Nada foi alterado.",
      ]),
    );
    await expect(getSectorJobTitles("sector-marketing")).resolves.toEqual(before);
  });
});

describe("casos de borda e D13", () => {
  it("\"+ Adicionar cargo\" só aparece a quem conclui o cadastro de cargo (D13)", async () => {
    const edit = ["structures.sectors.read", "structures.sectorJobTitles.update", "structures.jobTitles.read"];
    grantOnly([
      ...edit,
      "structures.jobTitles.create",
      "users.roles.read",
      "users.jobTitleRoles.update",
    ]);
    await render(SectorJobTitlesScreen, { ...reception, roles: ["hr"] });
    expect(hasAction("Adicionar cargo")).toBe(true);
    act(() => renderer.unmount());

    grantOnly(edit);
    await render(SectorJobTitlesScreen, { ...reception, roles: ["hr"] });
    expect(hasButton("Salvar alterações")).toBe(true);
    expect(hasAction("Adicionar cargo")).toBe(false);
  });

  it("sem a leitura do catálogo, oferece só os cargos já vinculados", async () => {
    const current = await getSectorJobTitles("sector-recepcao");
    const list = jest.spyOn(jobTitlesService, "listJobTitles");
    grantOnly(["structures.sectors.read", "structures.sectorJobTitles.update"]);
    await render(SectorJobTitlesScreen, { ...reception, roles: ["hr"] });

    expect(checkboxes()).toHaveLength(current.jobTitles.length);
    expect(list).not.toHaveBeenCalled();
  });

  it("só ver (VINC 08.33): aviso, sem barra", async () => {
    await render(SectorJobTitlesScreen, { ...reception, roles: ["manager"] });

    expect(texts()).toContain("Cargos do setor");
    expect(texts()).toContain("Você pode ver, mas não editar, os cargos deste setor.");
    expect(renderer.root.findAll((node) => node.props.testID === "selection-action-bar")).toHaveLength(0);
    expect(hasButton("Salvar alterações")).toBe(false);
  });

  it("503 na consulta prévia (VINC 10.08): mantém a seleção, não grava e \"Tentar novamente\" consulta de novo", async () => {
    // Retirar o Auxiliar de Copa da Copa simula o Serviço de Usuários indisponível no mock.
    const before = await getSectorJobTitles("sector-copa");
    await render(SectorJobTitlesScreen, { params: { id: "sector-copa" } });
    await toggle("Auxiliar de Copa");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não foi possível salvar agora",
        "O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado.",
      ]),
    );
    expect(hasButton("Fechar")).toBe(true);
    expect(checkbox("Auxiliar de Copa").props.accessibilityState.checked).toBe(false);
    expect(hasButton("Salvar alterações (1)")).toBe(true);
    await expect(getSectorJobTitles("sector-copa")).resolves.toEqual(before);

    const impact = jest.spyOn(sectorsService, "getSectorJobTitlesRemovalImpact");
    await pressButton("Tentar novamente");
    expect(impact).toHaveBeenCalledTimes(1);
  });

  it("503 na gravação (VINC 10.08): \"Tentar novamente\" grava de novo", async () => {
    jest
      .spyOn(sectorsService, "replaceSectorJobTitles")
      .mockRejectedValueOnce(
        new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" }),
      );
    await render(SectorJobTitlesScreen, reception);
    await toggle("Analista Financeiro");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain("Não foi possível salvar agora");

    await pressButton("Tentar novamente");

    expect(texts()).toContain("Alterações salvas.");
  });

  it("sem internet (VINC 08.43): as marcações continuam e \"Tentar novamente\" grava", async () => {
    jest
      .spyOn(sectorsService, "replaceSectorJobTitles")
      .mockRejectedValueOnce(new ApiRequestError("x", { status: 0, code: "NETWORK_ERROR" }));
    await render(SectorJobTitlesScreen, reception);
    await toggle("Analista Financeiro");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain(
      "Sem internet. Suas marcações continuam aqui e podem ser salvas quando a internet voltar.",
    );
    await retrySave();
    expect(texts()).toContain("Alterações salvas.");
  });

  it("sem permissão de leitura: estado \"sem permissão\", com o título mantido", async () => {
    await render(SectorJobTitlesScreen, { ...reception, roles: ["sem-permissao"] });

    expect(texts()).toEqual(
      expect.arrayContaining(["Cargos do setor", "Você não tem acesso a esta área"]),
    );
  });

  it.each([
    ["503", new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" })],
    ["falha de rede", new ApiRequestError("Sem conexão.", { status: 0, code: "NETWORK_ERROR" })],
  ])("erro de carregamento (%s) com \"Tentar novamente\"", async (_label, error) => {
    jest.spyOn(sectorsService, "getSectorJobTitles").mockRejectedValueOnce(error);
    await render(SectorJobTitlesScreen, reception);

    expect(texts()).toContain("Não foi possível carregar os cargos do setor");

    await pressButton("Tentar novamente");

    expect(texts()).not.toContain("Não foi possível carregar os cargos do setor");
    expect(texts()).toContain("Cargos do setor");
  });

  it("erro de carregamento da lista de setores com \"Tentar novamente\"", async () => {
    jest
      .spyOn(sectorsService, "listSectors")
      .mockRejectedValueOnce(new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" }));
    await render(SectorsScreen);

    expect(texts()).toContain("Não foi possível carregar os setores");
    // VINC 08.27: a barra fixa continua.
    expect(hasButton("Adicionar setor")).toBe(true);

    await pressButton("Tentar novamente");

    expect(renderer.root.findAllByType(LinkCard).length).toBeGreaterThan(0);
  });
});
