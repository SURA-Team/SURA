// Ordem das listas, igual em todas (AJUSTE-034; SET 06.01 e CARG 07.02).
const React = require("react");
const { StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const Icon = require("@/components/ui/Icon").default;
const { default: SortControl, sortRowStyles } = require("@/components/ui/SortControl");
const {
  DEFAULT_LIST_SORT,
  describeSort,
  formatSortCriterion,
  toggleSortCriterion,
  toggleSortOrder,
} = require("@/components/ui/SortControl/list-sort");

const sortOf = (sortBy, sortOrder) => ({ sortBy, sortOrder });

describe("contas da ordem", () => {
  it("abre por nome, de A a Z", () => {
    expect(DEFAULT_LIST_SORT).toEqual(sortOf("name", "asc"));
  });

  it("ao trocar o critério, \"Data\" começa dos mais recentes e \"Nome\", de A a Z", () => {
    expect(toggleSortCriterion(sortOf("name", "asc"))).toEqual(sortOf("createdAt", "desc"));
    // A direção de antes não passa para o outro critério.
    expect(toggleSortCriterion(sortOf("name", "desc"))).toEqual(sortOf("createdAt", "desc"));
    expect(toggleSortCriterion(sortOf("createdAt", "desc"))).toEqual(sortOf("name", "asc"));
    expect(toggleSortCriterion(sortOf("createdAt", "asc"))).toEqual(sortOf("name", "asc"));
  });

  it("usa o campo de data da lista, como `uploadedAt` em Arquivos", () => {
    expect(toggleSortCriterion(sortOf("name", "asc"), "uploadedAt")).toEqual(
      sortOf("uploadedAt", "desc"),
    );
    expect(formatSortCriterion(sortOf("uploadedAt", "desc"))).toBe("Data");
    expect(toggleSortCriterion(sortOf("uploadedAt", "desc"), "uploadedAt")).toEqual(
      sortOf("name", "asc"),
    );
  });

  it("inverter muda só a direção", () => {
    expect(toggleSortOrder(sortOf("name", "asc"))).toEqual(sortOf("name", "desc"));
    expect(toggleSortOrder(sortOf("createdAt", "desc"))).toEqual(sortOf("createdAt", "asc"));
  });

  it.each([
    ["name", "asc", "Nome, de A a Z"],
    ["name", "desc", "Nome, de Z a A"],
    ["createdAt", "desc", "Data, mais recentes primeiro"],
    ["createdAt", "asc", "Data, mais antigos primeiro"],
  ])("%s em %s é \"%s\" por extenso", (sortBy, sortOrder, description) => {
    expect(describeSort(sortOf(sortBy, sortOrder))).toBe(description);
  });
});

describe("SortControl", () => {
  let renderer;
  let onChange;

  function render(props) {
    onChange = jest.fn();
    act(() => {
      renderer = create(React.createElement(SortControl, { onChange, ...props }));
    });
  }

  function pressable(label) {
    return renderer.root.findAll(
      (node) =>
        node.props.accessibilityLabel === label &&
        node.props.accessibilityRole === "button" &&
        typeof node.props.onPress === "function",
    )[0];
  }

  const styleOf = (node) => {
    const { style } = node.props;
    return StyleSheet.flatten(typeof style === "function" ? style({ pressed: false }) : style);
  };

  afterEach(() => act(() => renderer.unmount()));

  it.each([
    ["name", "asc", "Ordenar: Nome", "arrow-up"],
    ["name", "desc", "Ordenar: Nome", "arrow-down"],
    ["createdAt", "desc", "Ordenar: Data", "arrow-down"],
    ["createdAt", "asc", "Ordenar: Data", "arrow-up"],
  ])("%s em %s mostra \"%s\" com %s", (sortBy, sortOrder, text, arrow) => {
    render({ sort: sortOf(sortBy, sortOrder) });

    expect(renderer.root.findAllByType(Text).map((node) => node.props.children)).toEqual([text]);
    expect(renderer.root.findAllByType(Icon).map((node) => node.props)).toEqual([
      expect.objectContaining({ color: "#4A45C0", name: arrow, size: 16 }),
    ]);
    expect(styleOf(renderer.root.findByType(Text))).toMatchObject({
      color: "#4A45C0",
      fontSize: 13,
      lineHeight: 19,
    });
  });

  it("tocar no texto troca o critério, e tocar na seta inverte a ordem", () => {
    render({ sort: DEFAULT_LIST_SORT });

    act(() => pressable("Ordenar por nome").props.onPress());
    expect(onChange).toHaveBeenLastCalledWith(sortOf("createdAt", "desc"));

    act(() => pressable("Ordem: Nome, de A a Z").props.onPress());
    expect(onChange).toHaveBeenLastCalledWith(sortOf("name", "desc"));
  });

  it("com `dateField`, a data pedida é a da lista", () => {
    render({ dateField: "uploadedAt", sort: DEFAULT_LIST_SORT });

    act(() => pressable("Ordenar por nome").props.onPress());
    expect(onChange).toHaveBeenLastCalledWith(sortOf("uploadedAt", "desc"));
  });

  it("o leitor de tela ouve a ordem por extenso e o que cada toque faz", () => {
    render({ sort: sortOf("createdAt", "desc") });

    expect(pressable("Ordenar por data").props.accessibilityHint).toBe(
      "Troca o critério entre nome e data",
    );
    expect(pressable("Ordem: Data, mais recentes primeiro").props.accessibilityHint).toBe(
      "Inverte a ordem da lista",
    );
  });

  it("os dois toques têm 44 ou mais, sem aumentar a linha nem sair da margem", () => {
    render({ sort: DEFAULT_LIST_SORT });
    const criterion = styleOf(pressable("Ordenar por nome"));
    const arrow = styleOf(pressable("Ordem: Nome, de A a Z"));
    const control = StyleSheet.flatten(renderer.root.findByType(SortControl).children[0].props.style);

    // A seta tem a altura do texto: os dois ficam lado a lado, esticados.
    expect(19 + 2 * criterion.paddingVertical).toBeGreaterThanOrEqual(44);
    expect(control.marginVertical).toBe(-criterion.paddingVertical);
    expect(arrow.paddingLeft + 16 + arrow.paddingRight).toBeGreaterThanOrEqual(44);
    // Desenho: 4 entre o texto e a seta, que termina na margem de 16 da tela.
    expect(arrow.paddingLeft + arrow.marginLeft).toBe(4);
    expect(control.marginRight).toBe(-arrow.paddingRight);
  });

  it("com a letra grande do sistema, a ordem desce para baixo do total, com a seta inteira", () => {
    render({ sort: DEFAULT_LIST_SORT });

    // O total cede até caber a maior palavra dele; menos que isso, a linha quebra.
    expect(StyleSheet.flatten(sortRowStyles.row).flexWrap).toBe("wrap");
    expect(StyleSheet.flatten(sortRowStyles.total)).toMatchObject({ flex: 1, minWidth: 140 });
    expect(styleOf(pressable("Ordenar por nome")).flexShrink).toBe(1);
    expect(styleOf(pressable("Ordem: Nome, de A a Z")).flexShrink).toBeUndefined();
    expect(renderer.root.findByType(Text).props.numberOfLines).toBeUndefined();
  });
});
