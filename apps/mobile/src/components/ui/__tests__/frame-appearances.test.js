// Aparências dos frames de cargo (conferência com o Figma de 2026-12-10), ligadas
// só por quem pede: sem a opção, cada componente continua como antes.
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));

const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const AppModal = require("@/components/ui/AppModal").default;
const Button = require("@/components/ui/Button").default;
const { BUTTON_DISABLED_APPEARANCES } = require("@/components/ui/Button");
const FilterChips = require("@/components/ui/FilterChips").default;
const { FILTER_CHIPS_APPEARANCES } = require("@/components/ui/FilterChips");
const FilterPanel = require("@/components/ui/FilterPanel").default;
const { FILTER_PANEL_PRESENTATIONS } = require("@/components/ui/FilterPanel");
const OptionSheet = require("@/components/ui/OptionSheet").default;
const { OPTION_SHEET_APPEARANCES } = require("@/components/ui/OptionSheet");
const PageHeading = require("@/components/ui/PageHeading").default;
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const { SEARCH_FILTER_APPEARANCES } = require("@/components/ui/SearchFilterBar");
const StateCard = require("@/components/ui/StateCard").default;
const { STATE_CARD_TONES } = require("@/components/ui/StateCard");
const Stepper = require("@/components/ui/Stepper").default;
const { STEPPER_VARIANTS } = require("@/components/ui/Stepper");
const { colors } = require("@/theme");

let renderer;

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function styleOf(node) {
  const { style } = node.props;
  return StyleSheet.flatten(typeof style === "function" ? style({ pressed: false }) : style) ?? {};
}

function pressable(label) {
  return renderer.root.find(
    (node) => typeof node.props.onPress === "function" && node.props.accessibilityLabel === label,
  );
}

function iconColors(name) {
  return renderer.root
    .findAll((node) => node.props.name === name && node.props.color !== undefined)
    .map((node) => node.props.color);
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("Button desabilitado", () => {
  it("esmaece por padrão", () => {
    render(<Button disabled label="Cadastrar cargo" onPress={() => {}} />);
    const style = styleOf(pressable("Cadastrar cargo"));
    expect(style.opacity).toBe(0.45);
  });

  it("fica cinza com NEUTRAL (CARG 07.13 e 07.26)", () => {
    render(
      <Button
        disabled
        disabledAppearance={BUTTON_DISABLED_APPEARANCES.NEUTRAL}
        iconLeft="plus"
        label="Adicionar cargo"
        onPress={() => {}}
      />,
    );
    const style = styleOf(pressable("Adicionar cargo"));
    expect(style.opacity).toBeUndefined();
    expect(style.backgroundColor).toBe(colors.palette.grey[200]);
    const label = renderer.root.find((node) => node.props.children === "Adicionar cargo");
    expect(StyleSheet.flatten(label.props.style).color).toBe(colors.palette.grey[400]);
    expect(iconColors("plus")).toEqual([colors.palette.grey[400]]);
  });
});

describe("SearchFilterBar", () => {
  function filterButton() {
    return pressable("Exibir filtros");
  }

  it("por padrão, o botão fica preenchido com o painel aberto", () => {
    render(<SearchFilterBar filtersVisible onFilterPress={() => {}} />);
    const button = renderer.root.find((node) => node.type === Button);
    expect(button.props.buttonStyle).toBe("primary");
  });

  it("na pílula, o painel aberto não preenche; o filtro aplicado preenche (CARG 07.04 e 07.05)", () => {
    render(
      <SearchFilterBar
        appearance={SEARCH_FILTER_APPEARANCES.PILL}
        filtersVisible
        onFilterPress={() => {}}
      />,
    );
    expect(styleOf(filterButton()).backgroundColor).toBe(colors.surface.default);
    expect(styleOf(filterButton()).borderRadius).toBe(22);

    act(() =>
      renderer.update(
        <SearchFilterBar
          appearance={SEARCH_FILTER_APPEARANCES.PILL}
          filterActive
          filterLabel="Filtros (1)"
          onFilterPress={() => {}}
        />,
      ),
    );
    expect(styleOf(filterButton()).backgroundColor).toBe(colors.brand.primary);
  });

  it("com highlightOnFocus, a busca com foco ganha a moldura roxa e o \"x\" limpa", () => {
    const onClear = jest.fn();
    render(
      <SearchFilterBar
        highlightOnFocus
        onChangeText={() => {}}
        onClear={onClear}
        onFilterPress={() => {}}
        placeholder="Buscar cargo"
        value="Zelador"
      />,
    );
    const input = renderer.root.find((node) => node.props.placeholder === "Buscar cargo" && node.props.onFocus);
    act(() => input.props.onFocus({}));
    const frame = renderer.root.find(
      (node) => StyleSheet.flatten(node.props.style)?.borderWidth === 2 && node.type === "View",
    );
    expect(StyleSheet.flatten(frame.props.style).borderColor).toBe(colors.brand.primary);

    act(() => pressable("Limpar busca").props.onPress());
    expect(onClear).toHaveBeenCalledTimes(1);
  });
});

describe("FilterChips cheio (CARG 07.05)", () => {
  it("chip roxo com o \"x\" branco e Limpar filtros", () => {
    const onRemove = jest.fn();
    const onClear = jest.fn();
    render(
      <FilterChips
        appearance={FILTER_CHIPS_APPEARANCES.FILLED}
        chips={[{ key: "status", label: "Inativas" }]}
        onClear={onClear}
        onRemove={onRemove}
      />,
    );
    expect(iconColors("x")).toEqual([colors.text.onBrand]);
    act(() => pressable("Remover o filtro Inativas").props.onPress());
    expect(onRemove).toHaveBeenCalledWith("status");
    expect(texts()).toContain("Limpar filtros");
  });
});

describe("FilterPanel em folha (CARG 07.04)", () => {
  const FIELDS = [
    {
      key: "status",
      label: "Situação",
      options: [
        { label: "Todas", value: "all" },
        { label: "Ativas", value: "active" },
        { label: "Inativas", value: "inactive" },
      ],
    },
  ];

  it("mostra as opções em chips, marca a escolhida e fecha pelo \"x\"", () => {
    const onChange = jest.fn();
    const onClose = jest.fn();
    const onApply = jest.fn();
    render(
      <FilterPanel
        applyLabel="Ver 3 cargos"
        fields={FIELDS}
        onApply={onApply}
        onChange={onChange}
        onClear={() => {}}
        onClose={onClose}
        presentation={FILTER_PANEL_PRESENTATIONS.SHEET}
        title="Filtrar cargos"
        values={{ status: "inactive" }}
        visible
      />,
    );

    expect(texts()).toEqual(
      expect.arrayContaining(["Filtrar cargos", "SITUAÇÃO", "Todas", "Ativas", "Inativas", "Ver 3 cargos", "Limpar"]),
    );
    expect(pressable("Inativas").props.accessibilityState).toEqual({ checked: true });
    expect(pressable("Todas").props.accessibilityState).toEqual({ checked: false });

    act(() => pressable("Ativas").props.onPress());
    expect(onChange).toHaveBeenCalledWith("status", "active");
    act(() => pressable("Fechar").props.onPress());
    expect(onClose).toHaveBeenCalledTimes(1);
    act(() => pressable("Ver 3 cargos").props.onPress());
    expect(onApply).toHaveBeenCalledTimes(1);
  });
});

describe("Stepper em barras (CARG 07.14 e 07.17)", () => {
  const STEPS = [
    { key: "data", label: "Dados" },
    { key: "review", label: "Revisão" },
  ];

  it("uma barra por etapa, roxa até a atual, e os rótulos embaixo", () => {
    const onStepPress = jest.fn();
    render(
      <Stepper
        currentStep={1}
        onStepPress={onStepPress}
        steps={STEPS}
        variant={STEPPER_VARIANTS.BARS}
      />,
    );

    expect([...new Set(texts())]).toEqual(["Dados", "Revisão"]);
    const tabs = renderer.root.findAll(
      (node) => node.props.accessibilityRole === "tab" && typeof node.props.onPress === "function",
    );
    expect(tabs.map((tab) => tab.props.accessibilityState.selected)).toEqual([false, true]);
    const barColors = () =>
      new Set(
        renderer.root
          .findAll((node) => StyleSheet.flatten(node.props.style)?.height === 4)
          .map((bar) => StyleSheet.flatten(bar.props.style).backgroundColor),
      );
    expect(barColors()).toEqual(new Set([colors.brand.primary]));
    act(() => tabs[0].props.onPress());
    expect(onStepPress).toHaveBeenCalledWith(0);

    act(() =>
      renderer.update(
        <Stepper currentStep={0} onStepPress={onStepPress} steps={STEPS} variant={STEPPER_VARIANTS.BARS} />,
      ),
    );
    expect(barColors()).toEqual(new Set([colors.brand.primary, colors.palette.grey[200]]));
  });
});

describe("OptionSheet em lista de seleção (CARG 07.15)", () => {
  it("subtítulo, caixas marcadas, nota e o \"x\"", () => {
    const onClose = jest.fn();
    render(
      <OptionSheet
        appearance={OPTION_SHEET_APPEARANCES.CHECKLIST}
        note="O perfil Administrador não pode ser dado a um cargo."
        onClose={onClose}
        onConfirm={() => {}}
        options={[
          { label: "Colaborador", value: "employee" },
          { label: "RH", value: "hr" },
        ]}
        selectedValues={["employee"]}
        subtitle="Escolha um ou mais"
        title="Perfis do cargo"
        visible
      />,
    );

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Perfis do cargo",
        "ESCOLHA UM OU MAIS",
        "Colaborador",
        "RH",
        "O perfil Administrador não pode ser dado a um cargo.",
        "Confirmar (1)",
      ]),
    );
    expect(pressable("Colaborador").props.accessibilityState).toEqual({ checked: true });
    expect(pressable("RH").props.accessibilityState).toEqual({ checked: false });
    act(() => pressable("Fechar").props.onPress());
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});

describe("AppModal com disco (CARG 07.25, 07.36 e 07.41)", () => {
  it("o ícone fica num disco da cor pedida", () => {
    render(
      <AppModal
        iconBackground={colors.palette.grey[100]}
        iconName="lock-dot"
        primaryAction={{ label: "Entendi" }}
        title="Sem permissão para esta ação"
        visible
      />,
    );
    const disc = renderer.root.find(
      (node) =>
        node.type === "View" &&
        StyleSheet.flatten(node.props.style)?.backgroundColor === colors.palette.grey[100],
    );
    expect(StyleSheet.flatten(disc.props.style)).toMatchObject({ width: 64, height: 64 });
  });
});

describe("StateCard neutro (CARG 07.09 e 07.32)", () => {
  it("disco cinza e ícone cinza", () => {
    render(<StateCard icon="search" title="Nenhum cargo encontrado" tone={STATE_CARD_TONES.NEUTRAL} />);
    expect(iconColors("search")).toEqual([colors.palette.grey[500]]);
  });
});

describe("PageHeading", () => {
  it("seta do Voltar roxa por padrão e azul-marinho com backIconColor", () => {
    render(<PageHeading onBack={() => {}} title="Detalhes do cargo" />);
    expect(iconColors("arrow-left")).toEqual([colors.brand.primary]);
    act(() =>
      renderer.update(
        <PageHeading backIconColor={colors.brand.deep} onBack={() => {}} title="Detalhes do cargo" />,
      ),
    );
    expect(iconColors("arrow-left")).toEqual([colors.brand.deep]);
  });
});
