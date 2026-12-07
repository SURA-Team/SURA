// SPEC-008, história de usuário 1: Vínculos → Propriedades → setores do tipo
// (VINC 03.1, 03.2, 09.1, 10.1, 11.1, 12.1 e 14), no modo de mock (ADR-021),
// pelos cenários de aceite do spec.md e pela seção 2 de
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
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const PageHeading = require("@/components/ui/PageHeading").default;
const LinkCard = require("@/features/links/components/LinkCard").default;
const { ApiRequestError } = require("@/services/http/errors");
const { resetPropertyTypeSectors } = require("@/services/mocks/property-type-sectors-store");
const sectorsService = require("@/services/sectors/sectors-service");
const { getPropertyTypeSectors, listSectors, replacePropertyTypeSectors } = sectorsService;
const {
  HANDOFF_KINDS,
  getItemHandoffContext,
  offerItemHandoff,
  resetItemHandoff,
} = require("@/features/links/item-handoff");
const PropertyTypesScreen = require("../../../app/links/properties/index").default;
const TypeSectorsScreen = require("../../../app/links/properties/[type]").default;

const ADMIN_ROLES = ["admin"];
const hotel = { params: { type: "hotel" } };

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
 * "+ Adicionar setor" e a volta da lista completa (VINC 15) com os setores
 * escolhidos, sem gravar (DEC-045; D15).
 */
async function addSectors(...names) {
  const { items } = await listSectors({ pageSize: 100 });
  await pressButton("Adicionar setor");
  offerItemHandoff(
    HANDOFF_KINDS.SECTORS_TO_ADD,
    names.map((name) => {
      const sector = items.find((item) => item.name === name);
      return { id: sector.id, name: sector.name };
    }),
  );
  await act(async () => {
    mockFocus.effect();
  });
}

/** Salvar alterações (N) e "Salvar troca" no aviso de alcance. */
async function saveThroughReach(label) {
  await pressButton(label);
  await pressButton("Salvar troca");
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  router.push.mockClear();
  router.replace.mockClear();
  resetPropertyTypeSectors();
  resetItemHandoff();
});

describe("cenário 1: Propriedades (VINC 03.1)", () => {
  it("mostra Sede e Hotéis com a quantidade de setores e \"Pode editar\", sem quantidade de propriedades", async () => {
    await render(PropertyTypesScreen);
    const cards = renderer.root.findAllByType(LinkCard);

    expect(cards.map((card) => card.props.title).sort()).toEqual(["Hotéis", "Sede"]);
    expect(texts()).toEqual(expect.arrayContaining(["5 setores", "Pode editar"]));
    // FR-017: nenhum card afirma a quantidade de propriedades do tipo.
    expect(texts().some((text) => /\d+ propriedades?/.test(text))).toBe(false);
  });

  it("mostra \"Só consulta\" a quem não pode editar", async () => {
    await render(PropertyTypesScreen, { roles: ["manager"] });

    expect(texts()).toContain("Só consulta");
    expect(texts()).not.toContain("Pode editar");
  });
});

describe("cenário 2: seleção com a barra fixa (VINC 03.2)", () => {
  it("conta as mudanças em \"Salvar alterações (N)\" e volta a desabilitar ao desfazer", async () => {
    await render(TypeSectorsScreen, hotel);

    expect(button("Salvar alterações").props.disabled).toBe(true);
    expect(hasButton("Cancelar")).toBe(true);

    await addSectors("Qualidade");
    await toggle("Copa");

    expect(button("Salvar alterações (2)").props.disabled).toBe(false);

    await toggle("Qualidade");
    await toggle("Copa");

    expect(hasButton("Salvar alterações (2)")).toBe(false);
    expect(button("Salvar alterações").props.disabled).toBe(true);
  });

  it("a barra fica fora da área de rolagem", async () => {
    await render(TypeSectorsScreen, hotel);
    const { ScrollView } = require("react-native");
    const [scroll] = renderer.root.findAllByType(ScrollView);
    const bars = renderer.root.findAll((node) => node.props.testID === "selection-action-bar");

    expect(bars.length).toBeGreaterThan(0);
    expect(scroll.findAll((node) => node.props.testID === "selection-action-bar")).toHaveLength(0);
  });

  it("não oferece setor inativo e mostra marcado o setor vinculado que ficou inativo", async () => {
    const before = await getPropertyTypeSectors("hotel");
    // Marketing é inativo; um vínculo anterior a inativação continua na lista.
    await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...before.sectors.map((sector) => sector.id), "sector-marketing"] },
      { etag: before.etag, roles: ADMIN_ROLES },
    );
    await render(TypeSectorsScreen, hotel);

    expect(checkbox("Marketing").props.accessibilityState.checked).toBe(true);
    resetPropertyTypeSectors();
    act(() => renderer.unmount());

    await render(TypeSectorsScreen, hotel);
    expect(checkboxes().map((node) => node.props.accessibilityLabel)).not.toContain("Marketing");
  });
});

describe("cenários 10 e 11: só os setores do tipo e a lista completa (DEC-045)", () => {
  it("mostra só os setores do tipo, sem ler todos os setores ativos", async () => {
    const current = await getPropertyTypeSectors("hotel");
    const list = jest.spyOn(sectorsService, "listSectors");
    await render(TypeSectorsScreen, hotel);

    expect(checkboxes().map((node) => node.props.accessibilityLabel).sort()).toEqual(
      current.sectors.map((sector) => sector.name).sort(),
    );
    expect(texts()).toContain(`${current.sectors.length} de ${current.sectors.length} selecionados`);
    expect(list).not.toHaveBeenCalled();
  });

  it("\"+ Adicionar setor\" abre a lista completa com os setores da seleção travados", async () => {
    const current = await getPropertyTypeSectors("hotel");
    await render(TypeSectorsScreen, hotel);
    await pressButton("Adicionar setor");

    expect(router.push).toHaveBeenCalledWith({
      pathname: "/links/properties/add-sectors",
      params: { type: "hotel" },
    });
    expect([...getItemHandoffContext(HANDOFF_KINDS.SECTORS_TO_ADD).lockedIds].sort()).toEqual(
      current.sectors.map((sector) => sector.id).sort(),
    );
  });

  it("os setores escolhidos voltam marcados, somam em N e nada é gravado", async () => {
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await render(TypeSectorsScreen, hotel);
    await toggle("Governança");
    await addSectors("Qualidade", "Tecnologia");

    expect(checkbox("Qualidade").props.accessibilityState.checked).toBe(true);
    expect(checkbox("Tecnologia").props.accessibilityState.checked).toBe(true);
    expect(checkbox("Governança").props.accessibilityState.checked).toBe(false);
    expect(button("Salvar alterações (3)").props.disabled).toBe(false);
    expect(replace).not.toHaveBeenCalled();
  });

  it("\"Recarregar e revisar\" descarta os setores acrescentados e não gravados", async () => {
    const before = await getPropertyTypeSectors("hotel");
    await render(TypeSectorsScreen, hotel);
    await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...before.sectors.map((sector) => sector.id), "sector-qualidade"] },
      { etag: before.etag, roles: ADMIN_ROLES },
    );
    await addSectors("Tecnologia");
    await saveThroughReach("Salvar alterações (1)");
    await pressButton("Recarregar e revisar");

    const names = checkboxes().map((node) => node.props.accessibilityLabel);
    expect(names).toContain("Qualidade");
    expect(names).not.toContain("Tecnologia");
  });

  it("no estado vazio, \"Adicionar setor\" abre a lista completa a quem pode editar", async () => {
    jest
      .spyOn(sectorsService, "getPropertyTypeSectors")
      .mockResolvedValueOnce({ type: "hotel", sectors: [], etag: "\"v0\"" });
    await render(TypeSectorsScreen, hotel);

    expect(texts()).toContain("Nenhum setor no tipo");
    await pressButton("Adicionar setor");
    expect(router.push).toHaveBeenCalledWith({
      pathname: "/links/properties/add-sectors",
      params: { type: "hotel" },
    });
  });
});

describe("cenário 3: aviso de alcance (VINC 14)", () => {
  it("só grava depois de \"Salvar troca\", com a lista completa e o ETag", async () => {
    const before = await getPropertyTypeSectors("hotel");
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await render(TypeSectorsScreen, hotel);
    await addSectors("Qualidade");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Esta troca vale para todo o tipo",
        "Os setores marcados passam a valer em todas as propriedades do tipo Hotéis. Setores desmarcados deixam de ser oferecidos nelas.",
      ]),
    );
    expect(hasButton("Voltar")).toBe(true);
    expect(replace).not.toHaveBeenCalled();

    await pressButton("Salvar troca");

    expect(replace).toHaveBeenCalledTimes(1);
    const [type, body, options] = replace.mock.calls[0];
    expect(type).toBe("hotel");
    expect([...body.sectorIds].sort()).toEqual(
      [...before.sectors.map((sector) => sector.id), "sector-qualidade"].sort(),
    );
    expect(new Set(body.sectorIds).size).toBe(body.sectorIds.length);
    expect(options).toMatchObject({ etag: before.etag });
  });

  it("\"Voltar\" fecha o aviso sem gravar e mantém a seleção", async () => {
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await render(TypeSectorsScreen, hotel);
    await addSectors("Qualidade");
    await pressButton("Salvar alterações (1)");
    await pressButton("Voltar");

    expect(texts()).not.toContain("Esta troca vale para todo o tipo");
    expect(replace).not.toHaveBeenCalled();
    expect(checkbox("Qualidade").props.accessibilityState.checked).toBe(true);
    expect(hasButton("Salvar alterações (1)")).toBe(true);
  });
});

describe("cenário 4: alterações salvas (VINC 09.1)", () => {
  it("mostra \"Alterações salvas\" com \"Fechar\" e volta a \"Salvar alterações\" desabilitado", async () => {
    await render(TypeSectorsScreen, hotel);
    await addSectors("Qualidade");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining(["Alterações salvas", "As alterações foram salvas e registradas."]),
    );
    expect(hasButton("Fechar")).toBe(true);
    expect(button("Salvar alterações").props.disabled).toBe(true);
    const after = await getPropertyTypeSectors("hotel");
    expect(after.sectors.map((sector) => sector.id)).toContain("sector-qualidade");
  });
});

describe("cenário 5: descartar alterações (VINC 10.1)", () => {
  it("com mudanças, \"Cancelar\" pede o descarte; \"Sim, descartar\" sai", async () => {
    await render(TypeSectorsScreen, hotel);
    await addSectors("Qualidade");
    await pressButton("Cancelar");

    expect(texts()).toContain("Descartar alterações?");
    expect(hasButton("Continuar editando")).toBe(true);
    expect(router.replace).not.toHaveBeenCalled();

    await pressButton("Sim, descartar");

    expect(router.replace).toHaveBeenCalledWith("/links/properties");
  });

  it("o voltar do cabeçalho também pede o descarte, e \"Continuar editando\" mantém a seleção", async () => {
    await render(TypeSectorsScreen, hotel);
    await addSectors("Qualidade");
    await act(async () => {
      renderer.root.findByType(PageHeading).props.onBack();
    });

    expect(texts()).toContain("Descartar alterações?");

    await pressButton("Continuar editando");

    expect(router.replace).not.toHaveBeenCalled();
    expect(checkbox("Qualidade").props.accessibilityState.checked).toBe(true);
  });

  it("sem mudanças, a tela fecha sem perguntar", async () => {
    await render(TypeSectorsScreen, hotel);
    await pressButton("Cancelar");

    expect(texts()).not.toContain("Descartar alterações?");
    expect(router.replace).toHaveBeenCalledWith("/links/properties");
  });
});

describe("cenário 6: conflito (VINC 11.1)", () => {
  it("não grava, avisa e \"Recarregar e revisar\" relê a lista e o ETag sem reenviar", async () => {
    const before = await getPropertyTypeSectors("hotel");
    await render(TypeSectorsScreen, hotel);

    // Outra pessoa inclui Qualidade enquanto a tela está aberta.
    await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...before.sectors.map((sector) => sector.id), "sector-qualidade"] },
      { etag: before.etag, roles: ADMIN_ROLES },
    );

    await addSectors("Tecnologia");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Esta lista foi alterada");
    expect(hasButton("Recarregar e revisar")).toBe(true);
    expect(hasButton("Salvar alterações (1)")).toBe(false);
    const current = await getPropertyTypeSectors("hotel");
    expect(current.sectors.map((sector) => sector.id)).not.toContain("sector-tecnologia");

    const read = jest.spyOn(sectorsService, "getPropertyTypeSectors");
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await pressButton("Recarregar e revisar");

    expect(read).toHaveBeenCalledWith("hotel");
    expect(replace).not.toHaveBeenCalled();
    expect(texts()).toContain("Setores incluídos: Qualidade. A lista já mostra a versão mais recente.");
    expect(checkbox("Qualidade").props.accessibilityState.checked).toBe(true);
    expect(button("Salvar alterações").props.disabled).toBe(true);
  });
});

describe("cenário 7: retirada bloqueada (VINC 12.1)", () => {
  it("mostra as propriedades e os usuários ativos, \"Ver colaboradores\" e \"Entendi\", sem mudar a lista", async () => {
    const before = await getPropertyTypeSectors("hotel");
    await render(TypeSectorsScreen, hotel);
    await toggle("Recepção");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Não é possível remover");
    const description = texts().find((text) => text.startsWith("Recepção tem usuários ativos"));
    expect(description).toMatch(
      /^Recepção tem usuários ativos em propriedades do tipo Hotéis\. Transfira ou inative esses usuários antes de remover o setor do tipo\./,
    );
    expect(description).toMatch(/Propriedades que impediram a retirada: .+ \(\d+ usuários? ativos?\)/);
    // Convites não impedem: aparecem só no complemento, sem o aviso a quem enviou (DEC-033 q4).
    expect(description).toMatch(
      /Ao remover o setor do tipo, 3 convites pendentes nas propriedades do tipo Hotéis serão cancelados\.$/,
    );
    expect(description).not.toMatch(/avisad/);
    expect(hasButton("Ver colaboradores")).toBe(true);
    expect(hasButton("Entendi")).toBe(true);
    await expect(getPropertyTypeSectors("hotel")).resolves.toEqual(before);
    // A seleção continua na tela.
    expect(checkbox("Recepção").props.accessibilityState.checked).toBe(false);
  });

  it("\"Ver colaboradores\" abre a lista de usuários filtrada pelo setor bloqueado", async () => {
    await render(TypeSectorsScreen, hotel);
    await toggle("Recepção");
    await saveThroughReach("Salvar alterações (1)");
    await pressButton("Ver colaboradores");

    expect(router.push).toHaveBeenCalledWith({
      pathname: "/users",
      params: { sectorId: "sector-recepcao" },
    });
  });

  it("sem convites, o bloqueio não tem o complemento", async () => {
    await render(TypeSectorsScreen, hotel);
    await toggle("Governança");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Não é possível remover");
    expect(texts().some((text) => /convite/.test(text))).toBe(false);
  });

  it("grava a retirada de setor só com convites pendentes", async () => {
    const first = await getPropertyTypeSectors("hotel");
    const ids = first.sectors.map((sector) => sector.id);
    await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...ids, "sector-qualidade"] },
      { etag: first.etag, roles: ADMIN_ROLES },
    );
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Alterações salvas");
    const after = await getPropertyTypeSectors("hotel");
    expect(after.sectors.map((sector) => sector.id).sort()).toEqual([...ids].sort());
  });
});

describe("cenário 8: nenhum setor marcado", () => {
  it("mostra o erro e não envia nada", async () => {
    const before = await getPropertyTypeSectors("hotel");
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await render(TypeSectorsScreen, hotel);
    for (const sector of before.sectors) await toggle(sector.name);
    await pressButton("Salvar alterações (5)");

    expect(texts()).toContain("Selecione ao menos um setor para o tipo.");
    expect(texts()).not.toContain("Esta troca vale para todo o tipo");
    expect(replace).not.toHaveBeenCalled();
  });
});

describe("cenário 9: Limpar seleção", () => {
  it("desmarca todos, o contador vai a 0 e as desmarcações entram em N", async () => {
    await render(TypeSectorsScreen, hotel);
    const total = checkboxes().length;

    expect(button("Limpar seleção").props.disabled).toBe(false);

    await pressButton("Limpar seleção");

    expect(texts()).toContain(`0 de ${total} selecionados`);
    expect(checkboxes().every((node) => node.props.accessibilityState.checked === false)).toBe(true);
    expect(button("Salvar alterações (5)").props.disabled).toBe(false);
    expect(button("Limpar seleção").props.disabled).toBe(true);
  });
});

describe("casos de borda", () => {
  it("só consulta: caixas desabilitadas, sem barra, sem \"Limpar seleção\" nem \"Adicionar setor\"", async () => {
    await render(TypeSectorsScreen, { ...hotel, roles: ["manager"] });

    expect(texts()).toContain("Setores do tipo");
    expect(checkbox("Recepção").props.accessibilityState.disabled).toBe(true);
    expect(renderer.root.findAll((node) => node.props.testID === "selection-action-bar")).toHaveLength(0);
    expect(hasButton("Salvar alterações")).toBe(false);
    expect(hasButton("Limpar seleção")).toBe(false);
    expect(hasButton("Adicionar setor")).toBe(false);
  });

  it("sem permissão de leitura: estado \"sem permissão\", com o título mantido", async () => {
    await render(TypeSectorsScreen, { ...hotel, roles: ["sem-permissao"] });

    expect(texts()).toEqual(
      expect.arrayContaining(["Setores — Hotéis", "Você não tem acesso a esta área"]),
    );
    expect(checkboxes()).toHaveLength(0);
  });

  it("503 do Serviço de Usuários: aviso de erro, seleção mantida e nova tentativa pelo mesmo botão", async () => {
    // Retirar Jurídico de Sede simula o Serviço de Usuários indisponível no mock.
    const before = await getPropertyTypeSectors("headquarters");
    await render(TypeSectorsScreen, { params: { type: "headquarters" } });
    await toggle("Jurídico");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Não foi possível salvar os setores do tipo. Tente novamente em instantes.");
    expect(texts()).not.toContain("Alterações salvas");
    expect(checkbox("Jurídico").props.accessibilityState.checked).toBe(false);
    await expect(getPropertyTypeSectors("headquarters")).resolves.toEqual(before);

    // Nova tentativa pelo mesmo botão, com outro setor marcado de volta.
    await toggle("Jurídico");
    await addSectors("Qualidade");
    expect(hasButton("Salvar alterações (1)")).toBe(true);
  });

  it("falha de rede na gravação: aviso de erro e nova tentativa pelo mesmo botão", async () => {
    jest
      .spyOn(sectorsService, "replacePropertyTypeSectors")
      .mockRejectedValueOnce(
        new ApiRequestError("Sem conexão.", { status: 0, code: "NETWORK_ERROR" }),
      );
    await render(TypeSectorsScreen, hotel);
    await addSectors("Qualidade");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Não foi possível salvar os setores do tipo. Tente novamente em instantes.");
    expect(checkbox("Qualidade").props.accessibilityState.checked).toBe(true);

    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Alterações salvas");
  });

  it("400 e 403 mostram as mensagens da seção 4.5", async () => {
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    replace.mockRejectedValueOnce(
      new ApiRequestError("Inválido.", { status: 400, code: "VALIDATION_ERROR", details: { field: "sectorIds" } }),
    );
    await render(TypeSectorsScreen, hotel);
    await addSectors("Qualidade");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain(
      "Um dos setores selecionados não existe mais. Nenhuma alteração foi feita. Atualize a lista e tente de novo.",
    );

    replace.mockRejectedValueOnce(new ApiRequestError("Proibido.", { status: 403, code: "FORBIDDEN" }));
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain(
      "Você não tem permissão para um dos setores selecionados. Nenhuma alteração foi feita.",
    );
  });
});

// O bloqueio conta só os usuários do setor nas propriedades do tipo, como o
// `org-api` e o contrato ("usuários ativos em qualquer propriedade do tipo").
describe("retirada de setor incluído por engano no tipo", () => {
  it("Recepção incluída na Sede sai sem bloqueio, mesmo com usuários nos hotéis", async () => {
    const sede = await getPropertyTypeSectors("headquarters");
    const ids = sede.sectors.map((sector) => sector.id);
    const included = await replacePropertyTypeSectors(
      "headquarters",
      { sectorIds: [...ids, "sector-recepcao"] },
      { etag: sede.etag, roles: ADMIN_ROLES },
    );

    const removed = await replacePropertyTypeSectors(
      "headquarters",
      { sectorIds: ids },
      { etag: included.etag, roles: ADMIN_ROLES },
    );

    expect(removed.sectors.map((sector) => sector.id)).not.toContain("sector-recepcao");
  });

  it("Recepção continua bloqueada nos hotéis, onde tem usuários", async () => {
    const hotel = await getPropertyTypeSectors("hotel");
    const ids = hotel.sectors.map((sector) => sector.id).filter((id) => id !== "sector-recepcao");

    await expect(
      replacePropertyTypeSectors("hotel", { sectorIds: ids }, { etag: hotel.etag, roles: ADMIN_ROLES }),
    ).rejects.toMatchObject({ code: "SECTOR_HAS_LINKED_USERS" });
  });
});
