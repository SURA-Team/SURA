// Cartão do menu Vínculos (TASK-ORG-045; VINC 02), o de Perfis e as variantes das
// listas: tipos de propriedade, setores e cargos (AJUSTE-025).
const React = require("react");
const { act, create } = require("react-test-renderer");
const Icon = require("@/components/ui/Icon").default;
const StatusBadge = require("@/components/ui/StatusBadge").default;
const LinkCard = require("@/features/links/components/LinkCard").default;
const { LINK_CARD_VARIANTS } = require("@/features/links/components/LinkCard");
const LinkList = require("@/features/links/components/LinkList").default;
const { LinkListHeader, LinkLoadMore } = require("@/features/links/components/LinkListControls");
const { colors, fontVariants } = require("@/theme");

function render(props) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(LinkCard, { title: "Setores", onPress: () => {}, ...props }));
  });
  return renderer;
}

function texts(renderer) {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function flatStyle(node) {
  const style =
    typeof node.props.style === "function" ? node.props.style({ pressed: false }) : node.props.style;
  return Object.assign({}, ...[style].flat(Infinity).filter(Boolean));
}

function textNode(renderer, text) {
  return renderer.root.find((node) => node.type === "Text" && node.props.children === text);
}

/** Estilo do cartão inteiro, que é o botão. */
function cardStyle(renderer) {
  return flatStyle(
    renderer.root.find((node) => node.props.accessibilityRole === "button" && node.props.onPress),
  );
}

describe("LinkCard", () => {
  it("com ícone, mostra o ícone do tipo, o selo com ícone e a contagem", () => {
    const renderer = render({
      icon: "list",
      lines: ["Cargos de cada setor"],
      badges: [{ label: "Pode editar", icon: "pencil" }],
      meta: "24 setores",
    });
    const iconNames = renderer.root.findAllByType(Icon).map((icon) => icon.props.name);

    expect(iconNames).toEqual(expect.arrayContaining(["list", "pencil", "chevron-right"]));
    expect(renderer.root.findByType(StatusBadge).props.icon).toBe("pencil");
    // Rodapé: a contagem à esquerda e o selo à direita (VINC 02 e 03.1).
    expect(texts(renderer)).toEqual(["Setores", "Cargos de cada setor", "24 setores", "Pode editar"]);
    expect(renderer.root.findByProps({ accessibilityRole: "button" }).props.accessibilityLabel).toBe(
      "Setores, Cargos de cada setor, Pode editar, 24 setores",
    );
  });

  it("sem ícone, mantém o cartão das listas, sem quadrado de ícone", () => {
    const renderer = render({ lines: ["Cargos de cada setor"], badges: [{ label: "Ativo" }] });
    const iconNames = renderer.root.findAllByType(Icon).map((icon) => icon.props.name);

    expect(iconNames).toEqual(["chevron-right"]);
    expect(texts(renderer)).toEqual(["Setores", "Cargos de cada setor", "Ativo"]);
  });

  it("o menu Vínculos e Perfis mantêm a sombra", () => {
    expect(cardStyle(render({ icon: "list" })).elevation).toBe(2);
    expect(cardStyle(render({})).elevation).toBe(2);
  });
});

// AJUSTE-025: cartão de cada tipo de propriedade (VINC 11.01).
describe("LinkCard do tipo de propriedade", () => {
  const props = {
    title: "Hotéis",
    icon: "building",
    badges: [{ label: "Pode editar", icon: "pencil" }],
    meta: "8 propriedades · 12 setores",
    variant: LINK_CARD_VARIANTS.PROPERTY_TYPE,
  };

  it("mostra as quantidades logo abaixo do nome e o selo à esquerda, embaixo", () => {
    const renderer = render(props);
    const badge = renderer.root.findByType(StatusBadge);

    expect(texts(renderer)).toEqual(["Hotéis", "8 propriedades · 12 setores", "Pode editar"]);
    expect(flatStyle(badge.parent).justifyContent).toBeUndefined();
    expect(badge.findByType(Icon).props.size).toBe(16);
  });

  it("não tem sombra", () => {
    const style = cardStyle(render(props));

    expect(style.borderWidth).toBe(1);
    expect(style.elevation).toBeUndefined();
    expect(style.shadowOpacity).toBeUndefined();
  });
});

// AJUSTE-025: listas de Setores e de Cargos num cartão só (VINC 08.23 e 08.44).
describe("listas de Setores e de Cargos", () => {
  const ACTIVE = { label: "Ativo", accessibilityLabel: "Situação: Ativo" };
  const row = {
    title: "Recepção",
    icon: "list",
    lines: ["Setor do tipo Hotéis"],
    badges: [ACTIVE],
    meta: "5 cargos",
    variant: LINK_CARD_VARIANTS.ROW,
  };

  it("a linha tem o selo ao lado do nome e a quantidade embaixo", () => {
    const renderer = render(row);
    const heading = renderer.root.findByType(StatusBadge).parent;

    expect(flatStyle(heading).flexDirection).toBe("row");
    expect(heading.findAll((node) => node.props.children === "Recepção").length).toBeGreaterThan(0);
    expect(texts(renderer)).toEqual(["Recepção", "Ativo", "Setor do tipo Hotéis", "5 cargos"]);
    expect(renderer.root.findByProps({ accessibilityRole: "button" }).props.accessibilityLabel).toBe(
      "Recepção, Setor do tipo Hotéis, Ativo, 5 cargos",
    );
  });

  it("o segundo selo, \"Sem perfil\", fica embaixo, no lugar da quantidade", () => {
    const renderer = render({ ...row, badges: [ACTIVE, { label: "Sem perfil" }], meta: undefined });

    expect(texts(renderer)).toEqual(["Recepção", "Ativo", "Setor do tipo Hotéis", "Sem perfil"]);
  });

  it("a lista é um cartão só, sem sombra, com divisor entre as linhas", () => {
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(
          LinkList,
          null,
          ["a", "b", "c"].map((key) => React.createElement(LinkCard, { ...row, key, onPress: () => {} })),
        ),
      );
    });
    const views = renderer.root.findAll((node) => node.type === "View").map(flatStyle);

    expect(renderer.root.findAllByType(LinkCard)).toHaveLength(3);
    expect(views.filter((style) => style.borderWidth === 1 && style.borderRadius === 16)).toHaveLength(1);
    expect(views.filter((style) => style.height === 1 && style.marginHorizontal === 16)).toHaveLength(2);
    expect(views.some((style) => style.elevation)).toBe(false);
    // O toque vale até as bordas: o respiro lateral é da linha, e não do cartão.
    expect(views.find((style) => style.borderRadius === 16).paddingHorizontal).toBeUndefined();
    expect(cardStyle(render(row)).paddingHorizontal).toBe(16);
  });

  it.each([
    ["uma linha, como nos Cargos", undefined, 1],
    ["duas linhas, como nos Setores", 2, 2],
  ])("o texto de apoio pode ter %s", (_name, lineLimit, expected) => {
    const renderer = render({ ...row, lineLimit });
    const line = renderer.root.find(
      (node) => node.type === "Text" && node.props.children === "Setor do tipo Hotéis",
    );

    expect(line.props.numberOfLines).toBe(expected);
  });

  it.each([
    ["asc", "chevron-down", "A–Z"],
    ["desc", "chevron-up", "Z–A"],
  ])("na ordem %s, a seta de \"Nome\" é %s", (sortOrder, iconName, order) => {
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(LinkListHeader, {
          itemLabels: ["setor", "setores"],
          onToggleSort: () => {},
          sortOrder,
          total: 24,
        }),
      );
    });

    expect(renderer.root.findAllByType(Icon).map((icon) => icon.props.name)).toEqual([iconName]);
    const sort = renderer.root.findByProps({ accessibilityLabel: `Ordenar por nome, ${order}` });
    const { paddingVertical } = flatStyle(sort);
    // Texto de 19 mais o respiro: alvo de toque de 44 ou mais.
    expect(19 + 2 * paddingVertical).toBeGreaterThanOrEqual(44);
  });

  it("\"Mostrar mais\" tem só o contorno roxo", () => {
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(LinkLoadMore, {
          entity: "os setores",
          hasMore: true,
          itemLabels: ["setor", "setores"],
          loaded: 10,
          nextCount: 10,
          onLoadMore: () => {},
          total: 24,
        }),
      );
    });

    expect(cardStyle(renderer)).toMatchObject({
      backgroundColor: "transparent",
      borderColor: colors.brand.primary,
      borderRadius: 12,
    });
    expect(textNode(renderer, "Mostrar mais 10")).toBeTruthy();
  });
});

// SPEC-008: "+ Adicionar" no fim da lista do bloco (D5) e "Limpar seleção"
// ao lado do contador (D4; DEC-033 q2).
describe("LinkChecklist", () => {
  const LinkChecklist = require("@/features/links/components/LinkChecklist").default;
  const { Text } = require("react-native");
  const choices = [
    { id: "a", name: "Copa" },
    { id: "b", name: "Recepção" },
  ];

  function renderChecklist(props) {
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(LinkChecklist, {
          title: "Setores do tipo",
          choices,
          selectedIds: ["a"],
          onToggle: () => {},
          ...props,
        }),
      );
    });
    return renderer;
  }

  function clearButton(renderer) {
    return renderer.root.findAll(
      (node) =>
        typeof node.type !== "string" &&
        node.props.accessibilityRole === "button" &&
        node.findAllByProps({ children: "Limpar seleção" }).length > 0,
    )[0];
  }

  it("mostra o rodapé depois das caixas de seleção", () => {
    const renderer = renderChecklist({ footer: React.createElement(Text, null, "+ Adicionar setor") });
    const labels = texts(renderer);

    expect(labels.indexOf("+ Adicionar setor")).toBeGreaterThan(labels.indexOf("Recepção"));
  });

  it("mostra \"Limpar seleção\" ao lado do contador, desabilitado com 0 marcados", () => {
    const onClear = jest.fn();
    let renderer = renderChecklist({ onClear });

    expect(texts(renderer)).toContain("1 de 2 selecionado");
    expect(clearButton(renderer).props.disabled).toBe(false);
    act(() => clearButton(renderer).props.onPress());
    expect(onClear).toHaveBeenCalledTimes(1);

    renderer = renderChecklist({ onClear, selectedIds: [] });
    expect(clearButton(renderer).props.disabled).toBe(true);
  });

  it("mostra os selos das linhas mudadas e a linha secundária (FR-021; VINC 08.06 e 08.07)", () => {
    const renderer = renderChecklist({
      badges: { a: ["added", "created"], b: ["removed"] },
      choices: [{ id: "a", name: "Copa", description: "Hotéis e Sede" }, choices[1]],
    });

    expect(texts(renderer)).toEqual(
      expect.arrayContaining(["Hotéis e Sede", "Adicionado", "Novo", "Retirado"]),
    );
    const labels = renderer.root
      .findAllByProps({ accessibilityRole: "checkbox" })
      .map((node) => node.props.accessibilityLabel);
    expect(labels).toEqual(expect.arrayContaining(["Copa, Adicionado, Novo", "Recepção, Retirado"]));
  });

  it("o título, o texto e a contagem têm a letra e a cor do frame (VINC 08.06)", () => {
    const renderer = renderChecklist({ description: "Texto do cartão.", onClear: () => {} });

    expect(flatStyle(textNode(renderer, "Setores do tipo"))).toMatchObject({
      ...fontVariants.inter.bold,
      fontSize: 16,
      color: colors.palette.grey[900],
    });
    expect(flatStyle(textNode(renderer, "Texto do cartão."))).toMatchObject({
      fontSize: 13,
      color: colors.palette.grey[500],
    });
    expect(flatStyle(textNode(renderer, "1 de 2 selecionado"))).toMatchObject({
      fontSize: 13,
      color: colors.brand.deep,
    });
    expect(flatStyle(textNode(renderer, "Limpar seleção")).fontSize).toBe(13);
  });

  it("a linha marcada fica em negrito, com a caixa roxa do frame", () => {
    const renderer = renderChecklist({});

    expect(flatStyle(textNode(renderer, "Copa"))).toMatchObject({
      ...fontVariants.inter.semiBold,
      fontSize: 16,
    });
    expect(flatStyle(textNode(renderer, "Recepção"))).toMatchObject({
      ...fontVariants.inter.regular,
      fontSize: 16,
    });
    const box = renderer.root.findByType(Icon).parent;
    expect(flatStyle(box).backgroundColor).toBe(colors.brand.primary);
  });

  it("o selo \"Retirado\" tem as cores do frame (VINC 08.31)", () => {
    const renderer = renderChecklist({ badges: { b: ["removed"] } });
    const label = textNode(renderer, "Retirado");

    expect(flatStyle(label)).toMatchObject({ ...fontVariants.inter.semiBold, color: "#7A4A00" });
    expect(flatStyle(label.parent.parent).backgroundColor).toBe("#FFF3D6");
  });

  it("não mostra \"Limpar seleção\" sem `onClear`", () => {
    expect(clearButton(renderChecklist({}))).toBeUndefined();
  });
});
