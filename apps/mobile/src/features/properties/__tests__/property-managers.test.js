// Vários responsáveis da propriedade no aplicativo (SPEC-013, história 1; T020 e
// T072): a etapa Contato do cadastro acrescenta pela folha "Adicionar
// responsáveis", retira e marca o principal; o detalhe mostra todos, com o
// principal primeiro e em destaque; o card da lista mostra o principal. As telas
// seguem os frames PROP 13.01 a 13.10 da página SPEC 013 do Figma.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-image", () => ({ Image: "ExpoImage" }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const Button = require("@/components/ui/Button").default;
const PropertyCard = require("../components/PropertyCard").default;
const PropertyContactStep = require("../components/PropertyContactStep").default;
const PropertyDetails = require("../components/PropertyDetails").default;
const PropertyManagersList = require("../components/PropertyManagersList").default;
const { PrimaryManagerBadge } = require("../components/PropertyManagersList");
const PropertyManagersSheet = require("../components/PropertyManagersSheet").default;
const { keyboardOverlap } = require("../components/PropertyManagersSheet");
const { Keyboard, StyleSheet } = require("react-native");
const { INITIAL_PROPERTY_FORM_VALUES } = require("../property-form-model");
const propertiesService = require("@/services/properties/properties-service");
const { MOCK_PROPERTY_MANAGERS } = require("@/services/mocks/fixtures/property-form-fixtures");

const [C1, C2, C3] = MOCK_PROPERTY_MANAGERS;

let renderer;
// Último estado do formulário, guardado depois de cada renderização.
const captured = { values: null };
// Avisos de disponibilidade dos candidatos que a etapa manda ao formulário.
const onAvailability = jest.fn();

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  captured.values = null;
  onAvailability.mockClear();
  jest.restoreAllMocks();
});

function texts() {
  return renderer.root
    .findAll((node) => node.type === "Text" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

/** Nomes da lista de responsáveis, na ordem da tela. */
function listedNames(names) {
  return texts().filter((text) => names.includes(text));
}

/** Quem tem o selo "Principal": sobe do selo até a linha com o nome. */
function primaryNames(names) {
  return renderer.root.findAllByType(PrimaryManagerBadge).map((badge) => {
    let node = badge.parent;
    let found;

    while (node && !found) {
      const inside = node
        .findAll((child) => typeof child.props.children === "string")
        .map((child) => child.props.children);
      found = names.find((name) => inside.includes(name));
      node = node.parent;
    }
    return found;
  });
}

function actionFor(label) {
  return renderer.root.find(
    (node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function",
  );
}

function addButton() {
  return renderer.root.find(
    (node) => node.type === Button && node.props.label === "Adicionar responsável",
  );
}

function sheet() {
  return renderer.root.findByType(PropertyManagersSheet);
}

/** Etapa Contato com o estado do formulário, como o `PropertyForm` faz. */
function ContactHarness({ initialValues, errors = {} }) {
  const [values, setValues] = React.useState(initialValues);

  React.useEffect(() => {
    captured.values = values;
  }, [values]);

  return React.createElement(PropertyContactStep, {
    errors,
    onChange: (fieldOrPatch, value) =>
      setValues((current) => ({
        ...current,
        ...(typeof fieldOrPatch === "string" ? { [fieldOrPatch]: value } : fieldOrPatch),
      })),
    onManagersAvailabilityChange: onAvailability,
    values,
  });
}

async function renderContact(initialValues = INITIAL_PROPERTY_FORM_VALUES, errors) {
  await act(async () => {
    renderer = create(React.createElement(ContactHarness, { errors, initialValues }));
  });
}

/** Marca as pessoas na folha e toca em "Adicionar (N)". */
async function addFromSheet(...people) {
  await act(async () => {
    addButton().props.onPress();
  });
  await act(async () => {
    sheet().props.onConfirm(people);
  });
}

async function press(node) {
  await act(async () => {
    node.props.onPress();
  });
}

const NAMES = [C1.name, C2.name, C3.name];

describe("cadastro: etapa Contato com vários responsáveis", () => {
  it("sem ninguém escolhido, mostra a orientação e \"Adicionar responsável\" (PROP 13.01)", async () => {
    await renderContact();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Contato e responsáveis",
        "Responsáveis",
        "Escolha uma ou mais pessoas. Uma delas será a principal.",
      ]),
    );
    expect(addButton().props.disabled).toBe(false);
    expect(renderer.root.findAllByType(PropertyManagersList)).toHaveLength(0);
    expect(onAvailability).toHaveBeenLastCalledWith(true);
  });

  it("a folha abre com os candidatos já carregados (PROP 13.02)", async () => {
    await renderContact();
    await press(addButton());

    expect(sheet().props.visible).toBe(true);
    expect(sheet().props.initialItems.map((item) => item.id)).toContain(C1.id);
    expect(sheet().props.remaining).toBe(5);
  });

  it("várias pessoas de uma vez: a primeira é a principal e traz o contato (cenários 1.1 e 1.2)", async () => {
    await renderContact();
    await addFromSheet(C1, C2);

    expect(renderer.root.findAllByType(PropertyManagersSheet)).toHaveLength(0);
    expect(listedNames(NAMES)).toEqual([C1.name, C2.name]);
    expect(primaryNames(NAMES)).toEqual([C1.name]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "2 responsáveis",
        "Tornar principal",
        "A pessoa principal toma as decisões e faz as aprovações da propriedade.",
      ]),
    );
    expect(captured.values.managers.map(({ id, primary }) => [id, primary])).toEqual([
      [C1.id, true],
      [C2.id, false],
    ]);
    expect(captured.values.phone).toBe("(41) 99999-0001");
    expect(captured.values.email).toBe(C1.email);
  });

  it("acrescentar depois não troca o principal (RN-ORG-36)", async () => {
    await renderContact({
      ...INITIAL_PROPERTY_FORM_VALUES,
      managers: [{ id: C1.id, name: C1.name, primary: true }],
    });
    await addFromSheet(C2);

    expect(primaryNames(NAMES)).toEqual([C1.name]);
    expect(captured.values.managers.map(({ id, primary }) => [id, primary])).toEqual([
      [C1.id, true],
      [C2.id, false],
    ]);
  });

  it("a folha não oferece quem já está na lista e para no que cabe no limite", async () => {
    await renderContact({
      ...INITIAL_PROPERTY_FORM_VALUES,
      managers: [{ id: C1.id, name: C1.name, primary: true }],
    });
    await press(addButton());

    expect(sheet().props.excludedIds).toEqual([C1.id]);
    expect(sheet().props.remaining).toBe(4);
  });

  it("\"Tornar principal\" troca o principal e mantém o anterior como adicional (RN-ORG-37)", async () => {
    await renderContact({
      ...INITIAL_PROPERTY_FORM_VALUES,
      managers: [
        { id: C1.id, name: C1.name, primary: true },
        { id: C2.id, name: C2.name, primary: false },
      ],
    });
    await press(actionFor(`Tornar ${C2.name} principal`));

    expect(primaryNames(NAMES)).toEqual([C2.name]);
    expect(captured.values.managers.map(({ id, primary }) => [id, primary])).toEqual([
      [C1.id, false],
      [C2.id, true],
    ]);
  });

  it("o \"x\" retira o responsável; quem sobra sozinho é o principal (RN-ORG-35)", async () => {
    await renderContact({
      ...INITIAL_PROPERTY_FORM_VALUES,
      managers: [
        { id: C1.id, name: C1.name, primary: true },
        { id: C2.id, name: C2.name, primary: false },
      ],
    });
    await press(actionFor(`Retirar ${C1.name}`));

    expect(listedNames(NAMES)).toEqual([C2.name]);
    expect(primaryNames(NAMES)).toEqual([C2.name]);
    expect(texts()).toContain("1 responsável");
  });

  it("retirar o principal com outros restantes não promove ninguém (RN-ORG-38)", async () => {
    await renderContact({
      ...INITIAL_PROPERTY_FORM_VALUES,
      managers: [
        { id: C1.id, name: C1.name, primary: true },
        { id: C2.id, name: C2.name, primary: false },
        { id: C3.id, name: C3.name, primary: false },
      ],
    });
    await press(actionFor(`Retirar ${C1.name}`));

    expect(listedNames(NAMES)).toEqual([C2.name, C3.name]);
    expect(primaryNames(NAMES)).toEqual([]);
    expect(captured.values.managers.some((manager) => manager.primary)).toBe(false);
  });

  it("sem responsável, o erro aparece no lugar da orientação (PROP 13.04)", async () => {
    await renderContact(INITIAL_PROPERTY_FORM_VALUES, {
      managers: "Escolha pelo menos um responsável.",
    });

    expect(texts()).toContain("Escolha pelo menos um responsável.");
    expect(texts()).not.toContain("Escolha uma ou mais pessoas. Uma delas será a principal.");
  });

  it("o erro da lista marca a moldura e fica abaixo dela (PROP 13.05)", async () => {
    await renderContact(
      {
        ...INITIAL_PROPERTY_FORM_VALUES,
        managers: [
          { id: C1.id, name: C1.name, primary: false },
          { id: C2.id, name: C2.name, primary: false },
        ],
      },
      { managers: "Escolha quem será o responsável principal." },
    );

    expect(renderer.root.findByType(PropertyManagersList).props.invalid).toBe(true);
    expect(texts()).toContain("Escolha quem será o responsável principal.");
    expect(texts()).not.toContain(
      "A pessoa principal toma as decisões e faz as aprovações da propriedade.",
    );
  });

  it("com 5, desabilita \"Adicionar responsável\" e explica o limite (FR-011, cenário 2.7)", async () => {
    const managers = MOCK_PROPERTY_MANAGERS.slice(0, 5).map((manager, index) => ({
      id: manager.id,
      name: manager.name,
      primary: index === 0,
    }));
    await renderContact({ ...INITIAL_PROPERTY_FORM_VALUES, managers });

    expect(addButton().props.disabled).toBe(true);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "5 de 5 responsáveis",
        "Já são 5 responsáveis, o máximo. Retire alguém para adicionar outra pessoa.",
      ]),
    );
  });

  it("sem conseguir carregar as pessoas, o campo fica indisponível (PROP 13.06)", async () => {
    jest
      .spyOn(propertiesService, "listPropertyManagers")
      .mockRejectedValue(new Error("Serviço indisponível"));
    await renderContact();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Indisponível",
        "Não foi possível carregar as pessoas agora. Tente novamente em alguns instantes.",
      ]),
    );
    expect(renderer.root.findAll((node) => node.type === Button && node.props.label === "Adicionar responsável")).toHaveLength(0);
    expect(onAvailability).toHaveBeenLastCalledWith(false);
  });
});

describe("folha \"Adicionar responsáveis\"", () => {
  const CANDIDATES = MOCK_PROPERTY_MANAGERS.slice(0, 4);

  async function renderSheet(props) {
    const onConfirm = jest.fn();

    await act(async () => {
      renderer = create(
        React.createElement(PropertyManagersSheet, {
          excludedIds: [],
          initialItems: CANDIDATES,
          onClose: jest.fn(),
          onConfirm,
          onSearch: jest.fn().mockResolvedValue(CANDIDATES),
          remaining: 5,
          visible: true,
          ...props,
        }),
      );
    });
    return onConfirm;
  }

  function option(name) {
    return renderer.root.find(
      (node) => node.props.accessibilityRole === "checkbox" && node.props.accessibilityLabel === name,
    );
  }

  function confirmButton() {
    return renderer.root.find((node) => node.type === Button);
  }

  it("o título fica a 12 do puxador e da busca, e o \"x\" mantém os 44 de toque (PROP 13.02; AJUSTE-034)", async () => {
    await renderSheet();

    const title = renderer.root.find(
      (node) => node.type === "Text" && node.props.children === "Adicionar responsáveis",
    );
    const close = renderer.root.find(
      (node) =>
        node.type === "View" &&
        node.props.accessibilityLabel === "Fechar" &&
        node.props.accessibilityRole === "button",
    );
    let sheetView = title.parent;
    while (sheetView.type !== "View") sheetView = sheetView.parent;

    // Na coluna da folha, com 12 entre os blocos, o título ocupa só a linha dele.
    expect(StyleSheet.flatten(sheetView.props.style)).toMatchObject({ gap: 12, paddingTop: 10 });
    expect(StyleSheet.flatten(title.props.style)).toMatchObject({ lineHeight: 26, marginRight: 32 });
    expect(StyleSheet.flatten(title.props.style).minHeight).toBeUndefined();
    expect(StyleSheet.flatten(close.props.style)).toMatchObject({
      position: "absolute",
      width: 44,
      height: 44,
    });
  });

  it("marca várias pessoas e confirma na ordem da marcação, com \"Adicionar (N)\"", async () => {
    const onConfirm = await renderSheet();

    expect(confirmButton().props.disabled).toBe(true);

    await press(option(CANDIDATES[1].name));
    await press(option(CANDIDATES[0].name));

    expect(confirmButton().props.label).toBe("Adicionar (2)");
    await press(confirmButton());

    expect(onConfirm.mock.calls[0][0].map((person) => person.id)).toEqual([
      CANDIDATES[1].id,
      CANDIDATES[0].id,
    ]);
  });

  it("não mostra quem já é responsável e desabilita o resto ao chegar no limite", async () => {
    await renderSheet({ excludedIds: [CANDIDATES[0].id], remaining: 1 });

    expect(
      renderer.root.findAll(
        (node) =>
          node.props.accessibilityRole === "checkbox" &&
          node.props.accessibilityLabel === CANDIDATES[0].name,
      ),
    ).toHaveLength(0);

    await press(option(CANDIDATES[1].name));

    expect(option(CANDIDATES[2].name).props.disabled).toBe(true);
    expect(option(CANDIDATES[1].name).props.disabled).toBe(false);
  });

  it("busca sem resultado no padrão do PROP 09.48, com \"Limpar busca\" (DEC-078, q5)", async () => {
    jest.useFakeTimers();
    try {
      const onSearch = jest.fn((query) => Promise.resolve(query ? [] : CANDIDATES));
      await renderSheet({ onSearch });
      const field = renderer.root.find(
        (node) => node.props.placeholder === "Buscar por nome" && typeof node.props.onChangeText === "function",
      );

      await act(async () => {
        field.props.onChangeText("Zé");
      });
      await act(async () => {
        jest.runOnlyPendingTimers();
      });

      const shown = texts();
      expect(shown).toContain("Nenhuma pessoa encontrada");
      expect(shown).toContain("Não encontramos pessoas para “Zé”. Revise a busca.");
      expect(shown).not.toContain("Ninguém encontrado com esse nome.");

      const clear = renderer.root.find(
        (node) => node.props.accessibilityRole === "button" && typeof node.props.onPress === "function" &&
          node.findAll((child) => child.props.children === "Limpar busca").length > 0,
      );
      await act(async () => {
        clear.props.onPress();
      });

      expect(option(CANDIDATES[0].name)).toBeDefined();
    } finally {
      jest.useRealTimers();
    }
  });

  it("sobe com o teclado e volta quando ele fecha (homologação do #150)", async () => {
    const handlers = {};
    jest.spyOn(Keyboard, "addListener").mockImplementation((name, handler) => {
      handlers[name] = handler;
      return { remove: jest.fn() };
    });
    await renderSheet();

    const overlay = renderer.root.find(
      (node) => node.props.accessibilityLabel === "Fechar" && typeof node.props.onLayout === "function",
    );
    const flat = (node) => StyleSheet.flatten(node.props.style);
    const sheetBox = () => overlay.find((node) => node !== overlay && node.props.style && typeof node.props.onPress === "function");

    await act(async () => {
      overlay.props.onLayout({ nativeEvent: { layout: { x: 0, y: 0, width: 390, height: 844 } } });
    });
    expect(flat(overlay).paddingBottom ?? 0).toBe(0);

    // O teclado de 336 cobre a parte de baixo da tela: a folha sobe essa altura
    // e fica no espaço que sobra acima dele.
    await act(async () => {
      handlers.keyboardWillShow({ endCoordinates: { screenY: 508, height: 336 } });
    });
    expect(flat(overlay).paddingBottom).toBe(336);
    expect(flat(sheetBox()).maxHeight).toBe(844 - 336 - 8);

    await act(async () => {
      handlers.keyboardWillHide({ endCoordinates: { screenY: 844, height: 0 } });
    });
    expect(flat(overlay).paddingBottom ?? 0).toBe(0);
    expect(flat(sheetBox()).maxHeight).toBe("60%");
  });

  it("não sobe quando a janela já encolheu com o teclado", () => {
    expect(keyboardOverlap({ y: 0, height: 508 }, 508)).toBe(0);
    expect(keyboardOverlap({ y: 0, height: 844 }, 508)).toBe(336);
    expect(keyboardOverlap(null, 508)).toBe(0);
    expect(keyboardOverlap({ y: 0, height: 844 }, null)).toBe(0);
  });
});

describe("detalhe: todos os responsáveis, com o principal em destaque", () => {
  const PROPERTY = Object.freeze({
    id: "property-5",
    name: "Rede Andrade Belém",
    type: "hotel",
    status: "active",
    document: "31480622000198",
    city: "Belém",
    state: "Pará",
    addressLine: "Avenida Central, 188 — Centro",
    sectors: [],
    history: [],
    managers: [
      { id: "manager-eduarda-nogueira", name: "Eduarda Nogueira", primary: false },
      { id: "manager-carla-meneses", name: "Carla Meneses", primary: true },
    ],
  });
  const DETAIL_NAMES = ["Carla Meneses", "Eduarda Nogueira", "Responsável"];

  function renderDetails(property) {
    act(() => {
      renderer = create(React.createElement(PropertyDetails, { property }));
    });
  }

  it("mostra todos, o principal primeiro e com o selo \"Principal\" (cenário 1.1, FR-005; PROP 13.07)", () => {
    renderDetails(PROPERTY);

    expect(texts()).toContain("Responsáveis");
    expect(listedNames(DETAIL_NAMES)).toEqual(["Carla Meneses", "Eduarda Nogueira"]);
    expect(primaryNames(DETAIL_NAMES)).toEqual(["Carla Meneses"]);
  });

  it("o responsável sem nome não impede o detalhe (PROP 13.09)", () => {
    renderDetails({
      ...PROPERTY,
      managers: [{ id: "manager-carla-meneses", primary: true }, PROPERTY.managers[0]],
    });

    expect(listedNames(DETAIL_NAMES)).toEqual(["Responsável", "Eduarda Nogueira"]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nome indisponível no momento",
        "Não foi possível mostrar o nome de um responsável agora.",
        "Rede Andrade Belém",
      ]),
    );
  });

  it("a propriedade inativa, sem responsáveis, mostra \"Não informado\" (RN-ORG-40)", () => {
    const { managers: _managers, ...inactive } = PROPERTY;
    renderDetails({ ...inactive, status: "inactive" });

    expect(renderer.root.findAllByType(PropertyManagersList)).toHaveLength(0);
    expect(texts()).toEqual(expect.arrayContaining(["Responsáveis", "Não informado"]));
  });
});

describe("lista: o principal no card", () => {
  const PROPERTY = Object.freeze({
    id: "property-5",
    name: "Rede Andrade Belém",
    status: "active",
    document: "31480622000198",
    collaboratorsCount: 14,
    managers: [
      { id: "manager-carla-meneses", name: "Carla Meneses", primary: true },
      { id: "manager-eduarda-nogueira", name: "Eduarda Nogueira", primary: false },
    ],
  });

  function renderCard(property) {
    act(() => {
      renderer = create(React.createElement(PropertyCard, { property, onPress: jest.fn() }));
    });
  }

  it("mostra só o responsável principal, entre o nome e o CNPJ (FR-005; PROP 13.10)", () => {
    renderCard(PROPERTY);

    // Cada linha de texto do card, na ordem, com os pedaços juntos.
    const lines = renderer.root
      .findAll((node) => node.type === "Text")
      .map((node) => [].concat(node.props.children).join(""));
    expect(lines).toContain("Responsável: Carla Meneses");
    expect(lines.join(" ")).not.toContain("Eduarda Nogueira");
    expect(lines.indexOf("Responsável: Carla Meneses")).toBeLessThan(
      lines.findIndex((line) => line.startsWith("CNPJ")),
    );
  });

  it("sem responsáveis ou sem o nome do principal, omite a linha", () => {
    renderCard({ ...PROPERTY, managers: undefined });
    expect(texts().join(" ")).not.toContain("Responsável:");
    act(() => renderer.unmount());

    renderCard({ ...PROPERTY, managers: [{ id: "manager-carla-meneses", primary: true }] });
    expect(texts().join(" ")).not.toContain("Responsável:");
  });
});
