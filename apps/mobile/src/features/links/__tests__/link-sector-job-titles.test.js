// SPEC-008, história de usuário 2: Vínculos → Setores, lista e cargos do setor
// (VINC 04.1, 04.2, 09.2, 10.2, 11.2 e 12.2), no modo de mock (ADR-021), pelos
// cenários de aceite do spec.md e pela seção 3 de
// contracts/regras-do-aplicativo.md.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(30000);

const mockSession = { user: { id: "user-admin", roles: ["admin"] }, params: {} };
// O último efeito de foco, para simular a volta da lista completa (DEC-045).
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
const Button = require("@/components/ui/Button").default;
const {
  LinkListHeader,
  LinkLoadMore,
} = require("@/features/links/components/LinkListControls");
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const LinkCard = require("@/features/links/components/LinkCard").default;
const { ApiRequestError } = require("@/services/http/errors");
const permissionsService = require("@/services/permissions/permissions-service");
const { resetSectorJobTitles } = require("@/services/mocks/sector-job-titles-store");
const sectorsService = require("@/services/sectors/sectors-service");
const { getSectorJobTitles, replaceSectorJobTitles } = sectorsService;
const jobTitlesService = require("@/services/job-titles/job-titles-service");
const {
  HANDOFF_KINDS,
  getItemHandoffContext,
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

function checkbox(name) {
  return renderer.root.find(
    (node) =>
      node.props.accessibilityRole === "checkbox" &&
      node.props.accessibilityLabel === name &&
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

/**
 * "+ Adicionar cargo" e a volta da lista completa (VINC 16) com os cargos
 * escolhidos, sem gravar (DEC-045; D15).
 */
async function addJobTitles(...names) {
  const { items } = await jobTitlesService.listJobTitles({ pageSize: 100 }, { roles: ADMIN_ROLES });
  await pressButton("Adicionar cargo");
  offerItemHandoff(
    HANDOFF_KINDS.JOB_TITLES_TO_ADD,
    names.map((name) => {
      const jobTitle = items.find((item) => item.name === name);
      return { id: jobTitle.id, name: jobTitle.name };
    }),
  );
  await act(async () => {
    mockFocus.effect();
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

describe("cenário 1: lista de setores (VINC 04.1)", () => {
  it("mostra busca, Filtros, cards com tipos, situação e cargos, \"Mostrar mais\" e \"Adicionar setor\" fixo", async () => {
    await render(SectorsScreen);
    const cards = renderer.root.findAllByType(LinkCard);

    expect(renderer.root.findAllByType(SearchFilterBar)).toHaveLength(1);
    // VINC 04.1: o total com o "Ordenar" acima e o "Mostrar mais" abaixo.
    expect(renderer.root.findAllByType(LinkListHeader)).toHaveLength(1);
    expect(renderer.root.findAllByType(LinkLoadMore)).toHaveLength(1);
    expect(cards.length).toBeGreaterThan(0);
    // Cada card: ícone, nome, tipos de propriedade, quantidade de cargos no
    // rodapé e situação.
    cards.forEach((card) => {
      expect(card.props.icon).toBe("grid");
      expect(card.props.title).toEqual(expect.any(String));
      expect(card.props.lines[0]).toMatch(/^Setor do tipo |^Sem tipo/);
      expect(card.props.meta).toMatch(/^\d+ cargos?$/);
      expect(["Ativo", "Inativo"]).toContain(card.props.badges[0].label);
    });
    // Barra fixa: fora da área de rolagem.
    expect(hasButton("Adicionar setor")).toBe(true);
    expect(insideScrollArea("Adicionar setor")).toBe(false);

    await pressButton("Adicionar setor");
    expect(router.push).toHaveBeenCalledWith("/sectors/new");
  });

  it("\"Mostrar mais\" acrescenta os seis seguintes e \"Nome\" inverte a ordem", async () => {
    await render(SectorsScreen);
    const firstNames = renderer.root.findAllByType(LinkCard).map((card) => card.props.title);

    expect(firstNames).toHaveLength(6);
    expect(texts()).toContain("Mostrando 6 de 20 setores");

    await pressButton("Mostrar mais 6");
    const names = renderer.root.findAllByType(LinkCard).map((card) => card.props.title);
    expect(names).toHaveLength(12);
    expect(names.slice(0, 6)).toEqual(firstNames);
    expect(texts()).toContain("Mostrando 12 de 20 setores");

    const sort = renderer.root.find(
      (node) => node.props.accessibilityLabel === "Ordenar por nome, A–Z" && typeof node.props.onPress === "function",
    );
    await act(async () => {
      sort.props.onPress();
    });
    await act(async () => {});
    const reversed = renderer.root.findAllByType(LinkCard).map((card) => card.props.title);
    // Ordem nova volta à primeira página, de Z a A.
    expect(reversed).toHaveLength(6);
    expect(reversed[0].localeCompare(reversed[5], "pt-BR")).toBeGreaterThan(0);
  });

  it("não mostra \"Adicionar setor\" a quem não pode cadastrar nem sem permissão de leitura", async () => {
    await render(SectorsScreen, { roles: ["manager"] });
    expect(hasButton("Adicionar setor")).toBe(false);
    act(() => renderer.unmount());

    await render(SectorsScreen, { roles: ["sem-permissao"] });
    expect(texts()).toEqual(expect.arrayContaining(["Setores", "Você não tem acesso a esta área"]));
    expect(hasButton("Adicionar setor")).toBe(false);
  });

  it("no vazio, o botão fica só no cartão", async () => {
    jest.spyOn(sectorsService, "listSectors").mockResolvedValue({
      items: [],
      pagination: { page: 1, pageSize: 6, totalItems: 0, totalPages: 0 },
    });
    await render(SectorsScreen);

    expect(texts()).toContain("Nenhum setor cadastrado ainda");
    expect(
      renderer.root.findAllByType(Button).filter((node) => node.props.label === "Adicionar setor"),
    ).toHaveLength(1);
    expect(insideScrollArea("Adicionar setor")).toBe(true);
  });
});

describe("cenário 2: sem resultados (VINC 04.1.3)", () => {
  it("mostra \"Limpar busca\", que limpa a busca", async () => {
    await render(SectorsScreen);
    await act(async () => {
      renderer.root.findByType(SearchFilterBar).props.onChangeText("zzz");
    });

    expect(texts()).toContain("Nenhum setor encontrado");

    await pressButton("Limpar busca");

    expect(texts()).not.toContain("Nenhum setor encontrado");
    expect(renderer.root.findByType(SearchFilterBar).props.value).toBe("");
    expect(renderer.root.findAllByType(LinkCard).length).toBeGreaterThan(0);
  });
});

describe("cenário 3: seleção \"Cargos do setor\" (VINC 04.2, 09.2 e 10.2)", () => {
  it("conta as mudanças, salva com \"Alterações salvas\" e volta a desabilitar", async () => {
    await render(SectorJobTitlesScreen, reception);

    expect(texts().some((text) => /^\d+ de \d+ selecionados?$/.test(text))).toBe(true);
    expect(button("Salvar alterações").props.disabled).toBe(true);

    await addJobTitles("Analista Financeiro");
    expect(button("Salvar alterações (1)").props.disabled).toBe(false);

    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain("Alterações salvas");
    expect(button("Salvar alterações").props.disabled).toBe(true);
    const after = await getSectorJobTitles("sector-recepcao");
    expect(after.jobTitles.map((jobTitle) => jobTitle.id)).toContain("job-title-financial-analyst");
  });

  it("com mudanças, \"Cancelar\" pede \"Sim, descartar\"; sem mudanças, sai sem perguntar", async () => {
    await render(SectorJobTitlesScreen, reception);
    await addJobTitles("Analista Financeiro");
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

describe("cenário 8: só os cargos do setor e a lista completa (DEC-045)", () => {
  it("mostra só os cargos do setor, sem ler o catálogo", async () => {
    const current = await getSectorJobTitles("sector-recepcao");
    const list = jest.spyOn(jobTitlesService, "listJobTitles");
    await render(SectorJobTitlesScreen, reception);

    expect(checkboxes().map((node) => node.props.accessibilityLabel).sort()).toEqual(
      current.jobTitles.map((jobTitle) => jobTitle.name).sort(),
    );
    expect(list).not.toHaveBeenCalled();
  });

  it("\"+ Adicionar cargo\" abre a lista completa com o nome do setor e os cargos travados", async () => {
    const current = await getSectorJobTitles("sector-recepcao");
    await render(SectorJobTitlesScreen, reception);
    await pressButton("Adicionar cargo");

    expect(router.push).toHaveBeenCalledWith({
      pathname: "/links/sectors/add-job-titles",
      params: { sectorId: "sector-recepcao" },
    });
    const context = getItemHandoffContext(HANDOFF_KINDS.JOB_TITLES_TO_ADD);
    expect(context.name).toBe("Recepção");
    expect([...context.lockedIds].sort()).toEqual(current.jobTitles.map((jobTitle) => jobTitle.id).sort());
  });

  it("os cargos escolhidos voltam marcados, somam em N e nada é gravado", async () => {
    const replace = jest.spyOn(sectorsService, "replaceSectorJobTitles");
    await render(SectorJobTitlesScreen, reception);
    await addJobTitles("Analista Financeiro");

    expect(checkbox("Analista Financeiro").props.accessibilityState.checked).toBe(true);
    expect(button("Salvar alterações (1)").props.disabled).toBe(false);
    expect(replace).not.toHaveBeenCalled();
  });
});

describe("cenário 4: lista vazia", () => {
  it("desmarcar todos e salvar envia `jobTitleIds: []`", async () => {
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

    expect(replace).toHaveBeenCalledWith(
      "sector-qualidade",
      { jobTitleIds: [] },
      expect.objectContaining({ etag: expect.any(String) }),
    );
    expect(texts()).toContain("Alterações salvas");
  });
});

describe("cenário 5: retirada bloqueada (VINC 12.2)", () => {
  it("um cargo: título, ocupantes, \"Ver colaboradores\" e \"Entendi\", sem mudar a lista", async () => {
    const before = await getSectorJobTitles("sector-recepcao");
    await render(SectorJobTitlesScreen, reception);
    await toggle("Recepcionista");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não é possível retirar o cargo",
        "Recepcionista tem 6 ocupantes neste setor. Transfira os ocupantes antes de retirar. Nenhuma alteração foi feita.",
      ]),
    );
    expect(hasButton("Ver colaboradores")).toBe(true);
    expect(hasButton("Entendi")).toBe(true);
    await expect(getSectorJobTitles("sector-recepcao")).resolves.toEqual(before);
  });

  it("com convites, o complemento aparece sem convites como impedimento", async () => {
    await render(SectorJobTitlesScreen, reception);
    await toggle("Recepcionista");
    await toggle("Concierge");
    await pressButton("Salvar alterações (2)");

    const description = texts().find((text) => text.startsWith("Recepcionista tem"));
    expect(description).toBe(
      "Recepcionista tem 6 ocupantes neste setor. Transfira os ocupantes antes de retirar. Nenhuma alteração foi feita.\n\n" +
        "Ao retirar, 1 convite pendente será cancelado.",
    );
  });

  it("vários cargos: \"Não é possível retirar os cargos\" com \"{cargo}: {n} ocupantes\"", async () => {
    jest.spyOn(sectorsService, "replaceSectorJobTitles").mockRejectedValueOnce(
      new ApiRequestError("O cargo possui ocupantes no setor.", {
        status: 409,
        code: "JOB_TITLE_HAS_LINKED_USERS",
        details: {
          jobTitles: [
            { id: "job-title-receptionist", name: "Recepcionista", linkedUsersCount: 6, effects: { pendingInvitationsCount: 0 } },
            { id: "job-title-concierge", name: "Concierge", linkedUsersCount: 1, effects: { pendingInvitationsCount: 2 } },
          ],
          effects: { pendingInvitationsCount: 3 },
        },
      }),
    );
    await render(SectorJobTitlesScreen, reception);
    await toggle("Recepcionista");
    await toggle("Concierge");
    await pressButton("Salvar alterações (2)");

    expect(texts()).toContain("Não é possível retirar os cargos");
    expect(texts()).toContain(
      "Alguns cargos têm ocupantes neste setor. Transfira os ocupantes antes de retirar. Nenhuma alteração foi feita.\n\n" +
        "Recepcionista: 6 ocupantes\nConcierge: 1 ocupante\n\n" +
        "Ao retirar, 3 convites pendentes para os cargos retirados neste setor serão cancelados.",
    );
  });

  it("\"Ver colaboradores\" abre a lista de usuários filtrada pelo cargo bloqueado", async () => {
    await render(SectorJobTitlesScreen, reception);
    await toggle("Recepcionista");
    await pressButton("Salvar alterações (1)");
    await pressButton("Ver colaboradores");

    expect(router.push).toHaveBeenCalledWith({
      pathname: "/users",
      params: { jobTitleId: "job-title-receptionist" },
    });
  });

  it("grava a retirada de cargo só com convites pendentes", async () => {
    await render(SectorJobTitlesScreen, reception);
    await toggle("Concierge");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain("Alterações salvas");
    const after = await getSectorJobTitles("sector-recepcao");
    expect(after.jobTitles.map((jobTitle) => jobTitle.id)).not.toContain("job-title-concierge");
  });
});

describe("cenário 6: conflito (VINC 11.2)", () => {
  it("avisa com \"Recarregar e revisar\" e não sobrescreve", async () => {
    const before = await getSectorJobTitles("sector-recepcao");
    await render(SectorJobTitlesScreen, reception);
    await replaceSectorJobTitles(
      "sector-recepcao",
      { jobTitleIds: [...before.jobTitles.map((jobTitle) => jobTitle.id), "job-title-it-support"] },
      { etag: before.etag, roles: ADMIN_ROLES },
    );

    await addJobTitles("Analista Financeiro");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Esta lista foi alterada",
        "Outra pessoa alterou os cargos do setor enquanto você editava. Recarregue para ver a versão mais recente.",
      ]),
    );
    expect(hasButton("Recarregar e revisar")).toBe(true);
    const current = await getSectorJobTitles("sector-recepcao");
    expect(current.jobTitles.map((jobTitle) => jobTitle.id)).not.toContain("job-title-financial-analyst");

    await pressButton("Recarregar e revisar");

    expect(checkbox("Analista de Suporte").props.accessibilityState.checked).toBe(true);
    expect(hasButton("Salvar alterações")).toBe(true);
  });
});

describe("cenário 7: setor inativo", () => {
  it("mostra a mensagem de setor inativo e nada muda", async () => {
    const before = await getSectorJobTitles("sector-marketing");
    await render(SectorJobTitlesScreen, { params: { id: "sector-marketing" } });
    await addJobTitles("Analista Financeiro");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain("Este setor está inativo e não recebe cargos. Nenhuma alteração foi feita.");
    await expect(getSectorJobTitles("sector-marketing")).resolves.toEqual(before);
  });
});

describe("casos de borda e D13", () => {
  it("\"+ Adicionar cargo\" abre a lista completa a quem edita os cargos do setor e lê o catálogo (D13 revista)", async () => {
    // Sem a permissão de cadastrar cargo: o "+ Cadastrar novo cargo" fica na lista completa.
    grantOnly([
      "structures.sectors.read",
      "structures.sectorJobTitles.update",
      "structures.jobTitles.read",
    ]);
    await render(SectorJobTitlesScreen, { ...reception, roles: ["hr"] });
    expect(hasButton("Adicionar cargo")).toBe(true);
    act(() => renderer.unmount());

    grantOnly(["structures.sectors.read", "structures.sectorJobTitles.update"]);
    await render(SectorJobTitlesScreen, { ...reception, roles: ["hr"] });
    expect(hasButton("Salvar alterações")).toBe(true);
    expect(hasButton("Adicionar cargo")).toBe(false);
  });

  it("só consulta: sem barra", async () => {
    await render(SectorJobTitlesScreen, { ...reception, roles: ["manager"] });

    expect(texts()).toContain("Cargos do setor");
    expect(renderer.root.findAll((node) => node.props.testID === "selection-action-bar")).toHaveLength(0);
    expect(hasButton("Salvar alterações")).toBe(false);
  });

  it("503 com o Serviço de Usuários indisponível mantém a seleção e não grava", async () => {
    // Retirar o Auxiliar de Copa da Copa simula o Serviço de Usuários indisponível no mock.
    const before = await getSectorJobTitles("sector-copa");
    await render(SectorJobTitlesScreen, { params: { id: "sector-copa" } });
    await toggle("Auxiliar de Copa");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain("Não foi possível salvar os cargos do setor. Tente novamente em instantes.");
    expect(checkbox("Auxiliar de Copa").props.accessibilityState.checked).toBe(false);
    expect(hasButton("Salvar alterações (1)")).toBe(true);
    await expect(getSectorJobTitles("sector-copa")).resolves.toEqual(before);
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

    await pressButton("Tentar novamente");

    expect(renderer.root.findAllByType(LinkCard).length).toBeGreaterThan(0);
  });
});
