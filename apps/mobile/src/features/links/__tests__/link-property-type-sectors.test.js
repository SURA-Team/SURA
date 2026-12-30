// SPEC-008, história de usuário 1: Vínculos → Propriedades → setores do tipo
// (VINC 08.01 a 08.22), no modo de mock (ADR-021),
// pelos cenários de aceite do spec.md e pela seção 2 de
// contracts/regras-do-aplicativo.md.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(30000);

const mockSession = { user: { id: "user-admin", roles: ["admin"] }, params: {} };
// O último efeito de foco, para simular a volta do cadastro de setor.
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
const AppModal = require("@/components/ui/AppModal").default;
const Button = require("@/components/ui/Button").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const PageHeading = require("@/components/ui/PageHeading").default;
const LinkCard = require("@/features/links/components/LinkCard").default;
const { ApiRequestError } = require("@/services/http/errors");
const { resetPropertyTypeSectors } = require("@/services/mocks/property-type-sectors-store");
const sectorsService = require("@/services/sectors/sectors-service");
const { getPropertyTypeSectors, listSectors, replacePropertyTypeSectors } = sectorsService;
const {
  HANDOFF_KINDS,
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
      // O selo da linha mudada entra no rótulo: "Copa, Retirado" (FR-021).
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

/** Ação por rótulo, seja `Button` ou link de texto, como "+ Adicionar setor". */
function hasAction(label) {
  return (
    renderer.root.findAll(
      (node) => node.props.label === label && typeof node.props.onPress === "function",
    ).length > 0
  );
}

function clearSelection() {
  return renderer.root.findAll(
    (node) =>
      node.props.accessibilityRole === "button" &&
      typeof node.props.onPress === "function" &&
      node.findAllByProps({ children: "Limpar seleção" }).length > 0,
  )[0];
}

/** "+ Adicionar setor" e a volta do cadastro com o setor novo (FR-018). */
async function createSector(sector) {
  const { items } = await listSectors({ pageSize: 100 });
  await pressButton("Adicionar setor");
  offerItemHandoff(HANDOFF_KINDS.CREATED_SECTOR, sector);
  jest.spyOn(sectorsService, "listSectors").mockResolvedValue({
    items: [...items, { ...sector, status: "active", presence: ["hotels"] }],
    pagination: { page: 1, pageSize: 100, totalItems: items.length + 1, totalPages: 1 },
  });
  await act(async () => {
    mockFocus.effect();
  });
}

/** Confirma o aviso de alcance (VINC 08.08). */
async function confirmReach() {
  await act(async () => {
    await renderer.root.findByType(AppModal).props.primaryAction.onPress();
  });
}

/** "Tentar novamente" do aviso de falha na gravação, que não repete o alcance. */
async function retrySave() {
  await act(async () => {
    await renderer.root
      .findAllByType(InlineAlert)
      .find((node) => node.props.action)
      .props.action.onPress();
  });
}

/** "Salvar alterações (N)" na barra e a confirmação do aviso de alcance. */
async function saveThroughReach(label) {
  await pressButton(label);
  await confirmReach();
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

describe("cenário 1: Propriedades (VINC 08.01 e 08.02)", () => {
  it("mostra Sede e Hotéis com as quantidades de propriedades e de setores e \"Pode editar\"", async () => {
    await render(PropertyTypesScreen);
    const cards = renderer.root.findAllByType(LinkCard);

    expect(cards.map((card) => card.props.title).sort()).toEqual(["Hotéis", "Sede"]);
    // AJUSTE-025: topo e cartões do VINC 11.01, com o selo no verde do frame.
    expect(renderer.root.findByType(PageHeading).props.variant).toBe("frame");
    cards.forEach((card) => {
      expect(card.props.variant).toBe("property-type");
      expect(card.props.badges[0]).toMatchObject({ background: "#E7F5EC", color: "#1F6B3D" });
    });
    const { propertiesCount } = await getPropertyTypeSectors("hotel");
    // VINC 11.01 (SPEC-011): "N propriedades · M setores".
    expect(texts()).toEqual(
      expect.arrayContaining([`${propertiesCount} propriedades · 5 setores`, "Pode editar"]),
    );
  });

  it("mostra \"Só ver\" a quem não pode editar", async () => {
    await render(PropertyTypesScreen, { roles: ["manager"] });

    expect(texts()).toContain("Só ver");
    expect(texts()).not.toContain("Pode editar");
  });
});

describe("cenário 2: seleção com a barra fixa (VINC 08.06 e 08.07)", () => {
  it("conta as mudanças em \"Salvar alterações (N)\" e volta a desabilitar ao desfazer", async () => {
    await render(TypeSectorsScreen, hotel);

    expect(renderer.root.findByType(PageHeading).props.variant).toBe("frame");
    expect(button("Salvar alterações").props.disabled).toBe(true);
    expect(hasButton("Cancelar")).toBe(true);

    await toggle("Qualidade");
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

describe("cenários 10 e 11: todos os setores ativos e o setor novo (FR-018)", () => {
  it("oferece todos os setores ativos, com os do tipo marcados e os tipos de propriedade de cada um", async () => {
    const current = await getPropertyTypeSectors("hotel");
    const { items, pagination } = await listSectors({ pageSize: 100 });
    await render(TypeSectorsScreen, hotel);

    expect(checkboxes().map((node) => node.props.accessibilityLabel).sort()).toEqual(
      items.map((sector) => sector.name).sort(),
    );
    expect(
      checkboxes()
        .filter((node) => node.props.accessibilityState.checked)
        .map((node) => node.props.accessibilityLabel)
        .sort(),
    ).toEqual(current.sectors.map((sector) => sector.name).sort());
    expect(texts()).toContain(`${current.sectors.length} de ${pagination.totalItems} selecionados`);
    expect(texts().some((text) => /^(Hotéis|Sede|Hotéis e Sede)$/.test(text))).toBe(true);
  });

  it("as linhas mudadas mostram \"Adicionado\" e \"Retirado\" (FR-021)", async () => {
    await render(TypeSectorsScreen, hotel);
    expect(texts()).not.toContain("Adicionado");

    await toggle("Qualidade");
    await toggle("Copa");

    expect(checkbox("Qualidade").props.accessibilityLabel).toBe("Qualidade, Adicionado");
    expect(checkbox("Copa").props.accessibilityLabel).toBe("Copa, Retirado");
  });

  it("\"+ Adicionar setor\" abre o cadastro, e o setor novo volta marcado, sem desfazer a seleção nem gravar", async () => {
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await render(TypeSectorsScreen, hotel);
    await toggle("Governança");
    await createSector({ id: "sector-novo", name: "Setor Novo" });

    expect(router.push).toHaveBeenCalledWith({ pathname: "/sectors/new", params: { origin: "links" } });
    expect(checkbox("Setor Novo").props).toMatchObject({
      accessibilityLabel: "Setor Novo, Adicionado, Novo",
      accessibilityState: { checked: true },
    });
    expect(checkbox("Governança").props.accessibilityState.checked).toBe(false);
    expect(hasButton("Salvar alterações (2)")).toBe(true);
    expect(texts()).toContain("Setor cadastrado e marcado. Salve para aplicar.");
    expect(replace).not.toHaveBeenCalled();
  });

  it("voltar do cadastro sem cadastrar não muda a seleção", async () => {
    await render(TypeSectorsScreen, hotel);
    await pressButton("Adicionar setor");
    await act(async () => {
      mockFocus.effect();
    });

    expect(button("Salvar alterações").props.disabled).toBe(true);
    expect(texts()).not.toContain("Setor cadastrado e marcado. Salve para aplicar.");
  });

  it("sem nenhum setor ativo, oferece o cadastro e mantém a barra desabilitada (VINC 08.15)", async () => {
    jest
      .spyOn(sectorsService, "getPropertyTypeSectors")
      .mockResolvedValueOnce({ type: "hotel", sectors: [], etag: "\"v0\"" });
    jest.spyOn(sectorsService, "listSectors").mockResolvedValueOnce({
      items: [],
      pagination: { page: 1, pageSize: 100, totalItems: 0, totalPages: 0 },
    });
    await render(TypeSectorsScreen, hotel);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhum setor ativo cadastrado",
        "Cadastre um setor para vinculá-lo a este tipo de propriedade.",
      ]),
    );
    expect(button("Salvar alterações").props.disabled).toBe(true);
    await pressButton("Adicionar setor");
    expect(router.push).toHaveBeenCalledWith({ pathname: "/sectors/new", params: { origin: "links" } });
  });
});

describe("cenário 3: aviso de alcance (VINC 08.08)", () => {
  it("só grava depois da confirmação, com a lista completa e o ETag", async () => {
    const before = await getPropertyTypeSectors("hotel");
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "A mudança vale para todas as propriedades deste tipo",
        `Os setores marcados passam a valer nas ${before.propertiesCount} propriedades do tipo Hotéis.`,
      ]),
    );
    expect(hasButton("Voltar")).toBe(true);
    expect(replace).not.toHaveBeenCalled();

    await confirmReach();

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
    await toggle("Qualidade");
    await pressButton("Salvar alterações (1)");
    await pressButton("Voltar");

    expect(texts()).not.toContain("A mudança vale para todas as propriedades deste tipo");
    expect(replace).not.toHaveBeenCalled();
    expect(checkbox("Qualidade").props.accessibilityState.checked).toBe(true);
    expect(hasButton("Salvar alterações (1)")).toBe(true);
  });
});

describe("cenário 4: alterações salvas (VINC 08.10)", () => {
  it("mostra \"Alterações salvas.\" no aviso, sem pop-up, e volta a \"Salvar alterações\" desabilitado", async () => {
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Alterações salvas.");
    expect(renderer.root.findByType(AppModal).props.visible).toBe(false);
    expect(texts()).not.toContain("Adicionado");
    expect(button("Salvar alterações").props.disabled).toBe(true);
    const after = await getPropertyTypeSectors("hotel");
    expect(after.sectors.map((sector) => sector.id)).toContain("sector-qualidade");
  });
});

describe("cenário 5: descartar alterações (VINC 08.18)", () => {
  it("com mudanças, \"Cancelar\" pede o descarte; \"Sim, descartar\" sai", async () => {
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await pressButton("Cancelar");

    expect(texts()).toContain("Descartar alterações?");
    expect(hasButton("Continuar editando")).toBe(true);
    expect(router.replace).not.toHaveBeenCalled();

    await pressButton("Sim, descartar");

    expect(router.replace).toHaveBeenCalledWith("/links/properties");
  });

  it("o voltar do cabeçalho também pede o descarte, e \"Continuar editando\" mantém a seleção", async () => {
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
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

describe("cenário 6: conflito (VINC 08.19)", () => {
  it("não grava, avisa e \"Atualizar e revisar\" relê a lista e o ETag sem reenviar", async () => {
    const before = await getPropertyTypeSectors("hotel");
    await render(TypeSectorsScreen, hotel);

    // Outra pessoa inclui Qualidade enquanto a tela está aberta.
    await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...before.sectors.map((sector) => sector.id), "sector-qualidade"] },
      { etag: before.etag, roles: ADMIN_ROLES },
    );

    await toggle("Tecnologia");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Esta lista foi alterada",
        "Outra pessoa mudou os setores enquanto você editava. Atualize a tela para ver como está agora.",
      ]),
    );
    expect(hasButton("Atualizar e revisar")).toBe(true);
    expect(hasButton("Salvar alterações (1)")).toBe(false);
    const current = await getPropertyTypeSectors("hotel");
    expect(current.sectors.map((sector) => sector.id)).not.toContain("sector-tecnologia");

    const read = jest.spyOn(sectorsService, "getPropertyTypeSectors");
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await pressButton("Atualizar e revisar");

    expect(read).toHaveBeenCalledWith("hotel");
    expect(replace).not.toHaveBeenCalled();
    expect(texts()).toContain("Setores incluídos: Qualidade. A lista já mostra a versão mais recente.");
    expect(checkbox("Qualidade").props.accessibilityState.checked).toBe(true);
    // A marcação não gravada sai: a pessoa refaz sobre a lista atual (D14).
    expect(checkbox("Tecnologia").props.accessibilityState.checked).toBe(false);
    expect(button("Salvar alterações").props.disabled).toBe(true);
  });
});

describe("cenário 7: retirada de setor, com a consulta prévia (VINC 10.01 a 10.07)", () => {
  it("mostra as propriedades com as pessoas ativas e só \"Entendi\", sem mudar a lista", async () => {
    const before = await getPropertyTypeSectors("hotel");
    await render(TypeSectorsScreen, hotel);
    await toggle("Recepção");
    await pressButton("Salvar alterações (1)");

    // VINC 10.03: a consulta prévia bloqueia antes do aviso de alcance.
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não é possível retirar o setor",
        "Recepção tem pessoas ativas nestas propriedades. Transfira as pessoas antes de retirar. Nada foi alterado.",
      ]),
    );
    expect(texts()).not.toContain("A mudança vale para todas as propriedades deste tipo");
    expect(texts().some((text) => /convite/i.test(text))).toBe(false);
    // Só as três primeiras propriedades têm linha; as demais ficam no resumo.
    expect(texts().some((text) => /^E mais \d+ propriedades?\.$/.test(text))).toBe(true);
    expect(texts().some((text) => /^\d+ pessoas?$/.test(text))).toBe(true);
    expect(hasButton("Entendi")).toBe(true);
    // Só "Entendi" (DEC-033 q5).
    expect(hasAction("Ver colaboradores")).toBe(false);
    await expect(getPropertyTypeSectors("hotel")).resolves.toEqual(before);
    // A seleção continua na tela.
    expect(checkbox("Recepção").props.accessibilityState.checked).toBe(false);
  });

  it("retirada só com convites: o alcance mostra a quantidade (VINC 10.01) e o sucesso, os cancelados (VINC 10.07)", async () => {
    const first = await getPropertyTypeSectors("hotel");
    const ids = first.sectors.map((sector) => sector.id);
    await replacePropertyTypeSectors(
      "hotel",
      { sectorIds: [...ids, "sector-qualidade"] },
      { etag: first.etag, roles: ADMIN_ROLES },
    );
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Qualidade sai do tipo Hotéis.",
        "2 convites pendentes serão cancelados.",
      ]),
    );
    expect(texts().join(" ")).not.toMatch(/avisad/i);

    await confirmReach();

    expect(texts()).toContain("Alterações salvas. 2 convites pendentes foram cancelados.");
    const after = await getPropertyTypeSectors("hotel");
    expect(after.sectors.map((sector) => sector.id).sort()).toEqual([...ids].sort());
  });

  it("sem convites, o alcance só tem a linha do setor que sai (VINC 10.02)", async () => {
    jest.spyOn(sectorsService, "getPropertyTypeSectorsRemovalImpact").mockResolvedValue({
      blocked: false,
      code: null,
      details: { sectors: [], effects: { pendingInvitationsCount: 0 } },
    });
    await render(TypeSectorsScreen, hotel);
    await toggle("Recepção");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toContain("Recepção sai do tipo Hotéis.");
    expect(texts().some((text) => /convite/i.test(text))).toBe(false);
  });

  it("recusa na gravação, depois da consulta prévia liberada, mostra o mesmo bloqueio", async () => {
    jest.spyOn(sectorsService, "getPropertyTypeSectorsRemovalImpact").mockResolvedValue({
      blocked: false,
      code: null,
      details: { sectors: [], effects: { pendingInvitationsCount: 0 } },
    });
    await render(TypeSectorsScreen, hotel);
    await toggle("Recepção");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Não é possível retirar o setor");
  });
});

describe("cenário 8: nenhum setor marcado", () => {
  it("mostra o erro e não envia nada", async () => {
    const before = await getPropertyTypeSectors("hotel");
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await render(TypeSectorsScreen, hotel);
    for (const sector of before.sectors) await toggle(sector.name);
    await pressButton("Salvar alterações (5)");

    expect(texts()).toContain("Marque pelo menos um setor para salvar.");
    expect(texts()).not.toContain("A mudança vale para todas as propriedades deste tipo");
    expect(replace).not.toHaveBeenCalled();
  });
});

describe("cenário 9: Limpar seleção", () => {
  it("desmarca todos, o contador vai a 0 e as desmarcações entram em N", async () => {
    await render(TypeSectorsScreen, hotel);
    const total = checkboxes().length;

    expect(clearSelection().props.disabled).toBe(false);

    await act(async () => clearSelection().props.onPress());

    expect(texts()).toContain(`0 de ${total} selecionados`);
    expect(checkboxes().every((node) => node.props.accessibilityState.checked === false)).toBe(true);
    expect(button("Salvar alterações (5)").props.disabled).toBe(false);
    expect(clearSelection().props.disabled).toBe(true);
  });
});

describe("casos de borda", () => {
  it("só ver (VINC 08.12): aviso, caixas desabilitadas, sem barra, sem \"Limpar seleção\" nem \"Adicionar setor\"", async () => {
    await render(TypeSectorsScreen, { ...hotel, roles: ["manager"] });

    expect(texts()).toContain("Setores do tipo");
    expect(checkbox("Recepção").props.accessibilityState.disabled).toBe(true);
    expect(renderer.root.findAll((node) => node.props.testID === "selection-action-bar")).toHaveLength(0);
    expect(hasButton("Salvar alterações")).toBe(false);
    expect(texts()).toContain("Você pode ver, mas não editar, os setores deste tipo.");
    expect(clearSelection()).toBeUndefined();
    expect(hasAction("Adicionar setor")).toBe(false);
  });

  it("sem permissão de leitura: estado \"sem permissão\", com o título mantido", async () => {
    await render(TypeSectorsScreen, { ...hotel, roles: ["sem-permissao"] });

    expect(texts()).toEqual(
      expect.arrayContaining(["Setores — Hotéis", "Você não tem acesso a esta área"]),
    );
    expect(checkboxes()).toHaveLength(0);
  });

  it("503 na consulta prévia (VINC 10.08): nada é gravado, seleção mantida e \"Tentar novamente\" consulta de novo", async () => {
    // Retirar Jurídico de Sede simula o Serviço de Usuários indisponível no mock.
    const before = await getPropertyTypeSectors("headquarters");
    await render(TypeSectorsScreen, { params: { type: "headquarters" } });
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    await toggle("Jurídico");
    await pressButton("Salvar alterações (1)");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não foi possível salvar agora",
        "O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado.",
      ]),
    );
    expect(hasButton("Fechar")).toBe(true);
    expect(texts()).not.toContain("Alterações salvas.");
    expect(checkbox("Jurídico").props.accessibilityState.checked).toBe(false);
    await expect(getPropertyTypeSectors("headquarters")).resolves.toEqual(before);

    const impact = jest.spyOn(sectorsService, "getPropertyTypeSectorsRemovalImpact");
    await pressButton("Tentar novamente");
    expect(impact).toHaveBeenCalledTimes(1);
    expect(replace).not.toHaveBeenCalled();
  });

  it("503 na gravação (VINC 10.08): \"Tentar novamente\" grava de novo, sem repetir o alcance", async () => {
    jest
      .spyOn(sectorsService, "replacePropertyTypeSectors")
      .mockRejectedValueOnce(
        new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" }),
      );
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await saveThroughReach("Salvar alterações (1)");

    expect(texts()).toContain("Não foi possível salvar agora");

    await pressButton("Tentar novamente");

    expect(texts()).toContain("Alterações salvas.");
  });

  it("sem internet (VINC 08.22): as marcações continuam e \"Tentar novamente\" grava", async () => {
    jest
      .spyOn(sectorsService, "replacePropertyTypeSectors")
      .mockRejectedValueOnce(
        new ApiRequestError("Sem conexão.", { status: 0, code: "NETWORK_ERROR" }),
      );
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await saveThroughReach("Salvar alterações (1)");

    const offline =
      "Sem internet. Suas marcações continuam aqui e podem ser salvas quando a internet voltar.";
    expect(texts()).toContain(offline);
    expect(checkbox("Qualidade").props.accessibilityState.checked).toBe(true);

    await retrySave();

    expect(texts()).toContain("Alterações salvas.");
    expect(texts()).not.toContain(offline);
  });

  it("durante a gravação, o aviso de alcance fecha e a barra mostra \"Salvando…\" (VINC 08.09)", async () => {
    let finish;
    jest.spyOn(sectorsService, "replacePropertyTypeSectors").mockReturnValueOnce(
      new Promise((resolve) => {
        finish = resolve;
      }),
    );
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
    await pressButton("Salvar alterações (1)");
    await act(async () => {
      renderer.root.findByType(AppModal).props.primaryAction.onPress();
    });

    expect(renderer.root.findByType(AppModal).props.visible).toBe(false);
    expect(button("Salvar alterações (1)").props).toMatchObject({ loading: true, loadingLabel: "Salvando…" });
    await act(async () => finish({ type: "hotel", sectors: [], etag: "\"v9\"" }));
  });

  it("erro de carregamento (VINC 08.16): mantém a barra desabilitada, e \"Tentar novamente\" recarrega", async () => {
    jest
      .spyOn(sectorsService, "getPropertyTypeSectors")
      .mockRejectedValueOnce(new ApiRequestError("x", { status: 503, code: "SERVICE_UNAVAILABLE" }));
    await render(TypeSectorsScreen, hotel);

    expect(texts()).toContain("Não foi possível carregar os setores do tipo");
    expect(button("Salvar alterações").props.disabled).toBe(true);

    await pressButton("Tentar novamente");
    expect(checkbox("Recepção").props.accessibilityState.checked).toBe(true);
  });

  it("400 e 403 mostram as mensagens da seção 4.5", async () => {
    const replace = jest.spyOn(sectorsService, "replacePropertyTypeSectors");
    replace.mockRejectedValueOnce(
      new ApiRequestError("Inválido.", { status: 400, code: "VALIDATION_ERROR", details: { field: "sectorIds" } }),
    );
    await render(TypeSectorsScreen, hotel);
    await toggle("Qualidade");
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
