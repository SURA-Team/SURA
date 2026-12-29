// Aparências dos frames de cargo (conferência com o Figma de 2026-12-10), ligadas
// só por quem pede: sem a opção, cada componente continua como antes.
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));

const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const AppModal = require("@/components/ui/AppModal").default;
const BackButton = require("@/components/ui/BackButton").default;
const Button = require("@/components/ui/Button").default;
const { BUTTON_DISABLED_APPEARANCES } = require("@/components/ui/Button");
const FilterChips = require("@/components/ui/FilterChips").default;
const { FILTER_CHIPS_APPEARANCES } = require("@/components/ui/FilterChips");
const FilterPanel = require("@/components/ui/FilterPanel").default;
const {
  FILTER_FIELD_DISPLAYS,
  FILTER_PANEL_PRESENTATIONS,
} = require("@/components/ui/FilterPanel");
const { ScrollView } = require("react-native");
const OptionSheet = require("@/components/ui/OptionSheet").default;
const { OPTION_SHEET_APPEARANCES } = require("@/components/ui/OptionSheet");
const PageHeading = require("@/components/ui/PageHeading").default;
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const {
  SEARCH_FILTER_APPEARANCES,
  SEARCH_FILTER_VARIANTS,
} = require("@/components/ui/SearchFilterBar");
const SelectField = require("@/components/ui/SelectField").default;
const StateCard = require("@/components/ui/StateCard").default;
const { STATE_CARD_TONES } = require("@/components/ui/StateCard");
const Stepper = require("@/components/ui/Stepper").default;
const { STEPPER_VARIANTS } = require("@/components/ui/Stepper");
const { colors, fontVariants } = require("@/theme");
const { APP_MODAL_APPEARANCES } = require("@/components/ui/AppModal");
const Card = require("@/components/ui/Card").default;
const { CARD_VARIANTS } = require("@/components/ui/Card");
const InlineNotice = require("@/components/ui/InlineNotice").default;
const { NOTICE_APPEARANCES } = require("@/components/ui/InlineNotice");
const { PAGE_HEADING_APPEARANCES } = require("@/components/ui/PageHeading");
const { STATE_CARD_APPEARANCES } = require("@/components/ui/StateCard");
const TextField = require("@/components/ui/TextField").default;
const { FIELD_APPEARANCES } = require("@/components/ui/TextField");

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

function iconSizes(name) {
  return renderer.root
    .findAll((node) => node.props.name === name && node.props.size !== undefined)
    .map((node) => node.props.size);
}

/** Estilo achatado do primeiro texto com esse conteúdo. */
function textStyle(content) {
  return StyleSheet.flatten(
    renderer.root.findAll((node) => node.props.children === content && node.props.style)[0].props
      .style,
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

describe("BackButton", () => {
  it.each([
    ["default", colors.brand.primary],
    ["frame", colors.brand.deep],
    ["entry", colors.brand.primary],
  ])("sem `color`, a aparência %s mantém a cor", (variant, color) => {
    render(<BackButton onPress={() => {}} variant={variant} />);
    expect(iconColors("arrow-left")).toEqual([color]);
    expect(textStyle("Voltar").color).toBe(color);
  });

  it("com `color`, muda a seta e o texto (NOTIF 40.03)", () => {
    render(<BackButton color={colors.brand.eyebrow} onPress={() => {}} variant="frame" />);
    expect(iconColors("arrow-left")).toEqual([colors.brand.eyebrow]);
    expect(textStyle("Voltar").color).toBe(colors.brand.eyebrow);
  });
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

describe("AppModal, espaço entre o texto e os botões (AJUSTE-034)", () => {
  /** Blocos do cartão, de cima para baixo, com a margem de baixo de cada um. */
  function bottomMargins(children) {
    render(
      <AppModal
        description="Os setores marcados passam a valer nas 8 propriedades."
        primaryAction={{ label: "Salvar alterações" }}
        title="A mudança vale para todas"
        variant="frame"
        visible
      >
        {children}
      </AppModal>,
    );
    const card = renderer.root.find(
      (node) => node.type === "View" && node.props.accessibilityRole === "alert",
    );
    return card.children.map((node) => styleOf(node).marginBottom ?? 0);
  }

  it.each([
    ["sem conteúdo", undefined],
    ["com `null`", null],
    ["com `false`", false],
    ["com uma lista vazia", []],
    ["com `null` e `false` juntos", [null, false]],
  ])("%s, só os 16 do texto (VINC 11.02)", (_name, children) => {
    // Título, texto e botões: nenhum bloco no meio.
    expect(bottomMargins(children)).toEqual([16, 16, 0]);
  });

  it("com a lista de efeitos, 16 também abaixo dela", () => {
    expect(bottomMargins([null, <Card key="efeitos" />])).toEqual([16, 16, 16, 0]);
  });

  it("quem passa `children` mantém a rolagem mesmo sem conteúdo, e o texto grande não corta os botões", () => {
    bottomMargins([null, false]);
    expect(renderer.root.findAllByType(ScrollView)).toHaveLength(1);
  });

  it("fora dos frames, o título continua preto", () => {
    render(<AppModal primaryAction={{ label: "Entendi" }} title="Sessão encerrada" visible />);
    expect(textStyle("Sessão encerrada").color).toBe(colors.text.black);
  });
});

describe("SearchFilterBar", () => {
  function filterButton() {
    return pressable("Exibir filtros");
  }

  it("a pílula das propriedades fica no meio da altura do campo (PROP 11.01; AJUSTE-034)", () => {
    render(<SearchFilterBar onFilterPress={() => {}} variant={SEARCH_FILTER_VARIANTS.PILL} />);
    // O campo tem 48, e a pílula, 44: sem o `center`, ela ficava presa em cima.
    expect(styleOf(filterButton())).toMatchObject({ alignSelf: "center", height: 44 });
  });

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
    // CARG 07.01: pílula de 43 (11 + 19 + 11 + borda), em raio total, no meio do
    // campo de 48 (AJUSTE-034).
    expect(styleOf(filterButton())).toMatchObject({
      alignSelf: "center",
      height: "auto",
      borderRadius: 999,
      borderWidth: 1,
      paddingVertical: 11,
      paddingHorizontal: 12,
    });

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
    // CARG 07.05: cheia, sem borda (41 de altura).
    expect(styleOf(filterButton()).borderWidth).toBe(0);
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

describe("FilterPanel em folha que rola (PROP 05.50)", () => {
  const TYPE = {
    key: "type",
    label: "Tipo de propriedade",
    placeholder: "Todos os tipos",
    display: FILTER_FIELD_DISPLAYS.SELECT,
    options: [
      { label: "Todos os tipos", value: "" },
      { label: "Hotel", value: "hotel" },
    ],
  };
  const REGION = {
    key: "region",
    label: "Região",
    display: FILTER_FIELD_DISPLAYS.LIST,
    hint: "A região vem do estado da propriedade.",
    options: [
      { label: "Todas as regiões", value: "" },
      { label: "Norte", value: "north" },
      { label: "Sul", value: "south" },
    ],
  };
  const STATUS = {
    key: "status",
    label: "Situação",
    options: [
      { label: "Todas", value: "all" },
      { label: "Ativas", value: "active" },
    ],
  };
  const handlers = {};

  beforeEach(() => {
    Object.assign(handlers, { onApply: jest.fn(), onChange: jest.fn(), onClear: jest.fn(), onClose: jest.fn() });
  });

  function renderPanel(fields, values = { type: "", region: "", status: "all" }) {
    render(
      <FilterPanel
        {...handlers}
        applyLabel="Ver 70 propriedades"
        fields={fields}
        presentation={FILTER_PANEL_PRESENTATIONS.SCROLL_SHEET}
        title="Filtrar propriedades"
        values={values}
        visible
      />,
    );
  }

  it("lista todas as opções à vista e marca a escolhida", () => {
    renderPanel([REGION], { region: "north" });

    expect(texts()).toEqual(
      expect.arrayContaining(["REGIÃO", "Todas as regiões", "Norte", "Sul", REGION.hint]),
    );
    expect(pressable("Norte").props.accessibilityState).toEqual({ checked: true });
    expect(pressable("Sul").props.accessibilityState).toEqual({ checked: false });
    act(() => pressable("Sul").props.onPress());
    expect(handlers.onChange).toHaveBeenCalledWith("region", "south");
  });

  it("os nomes dos campos não têm letras espaçadas", () => {
    renderPanel([STATUS, TYPE, REGION]);

    for (const label of ["SITUAÇÃO", "Tipo de propriedade", "REGIÃO"]) {
      expect(textStyle(label)).toMatchObject({ fontSize: 13, color: colors.palette.grey[600] });
      expect(textStyle(label).letterSpacing ?? 0).toBe(0);
    }
  });

  it("o campo que abre mostra a escolha em texto escuro e o aviso em cinza", () => {
    renderPanel([TYPE]);
    expect(textStyle("Todos os tipos").color).toBe(colors.palette.grey[900]);

    act(() => pressable("Tipo de propriedade").props.onPress());
    expect(texts()).toContain("Hotel");
    act(() => renderer.unmount());

    renderPanel([{ ...TYPE, placeholder: "Indisponível" }]);
    expect(textStyle("Indisponível").color).toBe(colors.palette.grey[500]);
  });

  it("\"Ver N\" e \"Limpar\", sem borda e abaixo dele, ficam fora da rolagem; o \"x\" fecha", () => {
    renderPanel([TYPE, REGION]);

    const inScroll = renderer.root
      .findByType(ScrollView)
      .findAll((node) => typeof node.props.children === "string")
      .map((node) => node.props.children);
    expect(inScroll).toContain("Todas as regiões");
    expect(inScroll).not.toContain("Limpar");
    expect(inScroll).not.toContain("Ver 70 propriedades");
    expect(texts().indexOf("Limpar")).toBeGreaterThan(texts().indexOf("Ver 70 propriedades"));

    const clear = renderer.root.find(
      (node) =>
        node.props.accessibilityRole === "button" &&
        typeof node.props.style === "function" &&
        node.props.onPress === handlers.onClear,
    );
    expect(styleOf(clear).borderWidth ?? 0).toBe(0);
    act(() => clear.props.onPress());
    expect(handlers.onClear).toHaveBeenCalledTimes(1);

    act(() => pressable("Fechar").props.onPress());
    expect(handlers.onClose).toHaveBeenCalledTimes(1);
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
    // CARG 07.14: barras de 5, com raio 3; a pendente em #E3E5EB.
    const barColors = () =>
      new Set(
        renderer.root
          .findAll((node) => StyleSheet.flatten(node.props.style)?.height === 5)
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
    expect(barColors()).toEqual(new Set([colors.brand.primary, colors.frames.stepTrack]));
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
        iconName="lock"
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

describe("AppModal nas tarefas (TAR 36.25; AJUSTE-033)", () => {
  it("o texto passa só 1 de cada lado da margem do cartão, para quebrar como no frame", () => {
    render(
      <AppModal
        description="Ele sai das suas tarefas e não volta."
        primaryAction={{ label: "Sim, excluir" }}
        title="Excluir este lembrete?"
        variant="frame"
        visible
      />,
    );
    expect(textStyle("Ele sai das suas tarefas e não volta.").marginHorizontal).toBe(-1);
    expect(textStyle("Excluir este lembrete?").marginHorizontal).toBeUndefined();
  });
});

describe("StateCard neutro (CARG 07.09 e 07.32)", () => {
  it("disco cinza e ícone cinza 500 nos frames de cargo", () => {
    render(
      <StateCard
        appearance={STATE_CARD_APPEARANCES.FRAME}
        icon="search"
        title="Nenhum cargo encontrado"
        tone={STATE_CARD_TONES.NEUTRAL}
      />,
    );
    expect(iconColors("search")).toEqual([colors.palette.grey[500]]);
  });

  it("fora dos frames, o ícone neutro é grey 600, como na dev (PROP 09)", () => {
    render(<StateCard icon="search" title="Nenhum setor encontrado" tone={STATE_CARD_TONES.NEUTRAL} />);
    expect(iconColors("search")).toEqual([colors.palette.grey[600]]);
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

describe("Aparência FRAME (CARG 07.01 a 07.45)", () => {
  it("PageHeading: Voltar de 16 numa linha de 44, título de 32 e subtítulo cinza", () => {
    render(<PageHeading onBack={() => {}} subtitle="Todos os cargos." title="Cargos" />);
    expect(textStyle("Todos os cargos.").color).toBe(colors.palette.grey[800]);

    act(() =>
      renderer.update(
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          onBack={() => {}}
          subtitle="Todos os cargos."
          title="Cargos"
        />,
      ),
    );
    expect(textStyle("Todos os cargos.").color).toBe(colors.palette.grey[500]);
    expect(textStyle("Cargos").lineHeight).toBe(32);
    expect(textStyle("Voltar")).toMatchObject({ fontSize: 16, lineHeight: 23 });
    expect(styleOf(pressable("Voltar"))).toMatchObject({ paddingTop: 13, paddingBottom: 8 });
  });

  it("InlineNotice: fundo rosado sem borda, ícone de 20 e texto em #B3261E", () => {
    render(
      <InlineNotice
        appearance={NOTICE_APPEARANCES.FRAME}
        message="Preencha os campos destacados para continuar."
      />,
    );
    const box = renderer.root.find((node) => node.props.accessibilityRole === "alert");
    expect(styleOf(box)).toMatchObject({
      backgroundColor: colors.frames.errorSurface,
      borderWidth: 0,
      paddingHorizontal: 14,
      paddingVertical: 12,
    });
    expect(iconSizes("alert-circle")).toEqual([20]);
    expect(textStyle("Preencha os campos destacados para continuar.").color).toBe(
      colors.frames.error,
    );
  });

  it("InlineNotice com título: os dois em #B3261E, com as linhas e o espaço do PROP 05.45", () => {
    render(
      <InlineNotice
        appearance={NOTICE_APPEARANCES.FRAME}
        message="O arquivo tem mais de 10 MB. Escolha outra foto."
        title="Não foi possível enviar a foto"
      />,
    );
    expect(textStyle("Não foi possível enviar a foto")).toMatchObject({
      ...fontVariants.inter.semiBold,
      fontSize: 14,
      lineHeight: 20,
      color: colors.frames.error,
    });
    expect(textStyle("O arquivo tem mais de 10 MB. Escolha outra foto.")).toMatchObject({
      ...fontVariants.inter.regular,
      fontSize: 13,
      lineHeight: 19,
      color: colors.frames.error,
    });
    const [, column] = renderer.root.find(
      (node) => node.type === "View" && node.props.accessibilityRole === "alert",
    ).children;
    expect(styleOf(column)).toMatchObject({ flex: 1, gap: 4 });
  });

  it("StateCard: ícone de 32, disco âmbar no aviso e contorno de raio 12 sem fundo", () => {
    render(
      <StateCard
        action={{ label: "Tentar novamente", onPress: () => {} }}
        appearance={STATE_CARD_APPEARANCES.FRAME}
        icon="alert-triangle"
        title="Não foi possível carregar os cargos"
        tone={STATE_CARD_TONES.WARNING}
      />,
    );
    expect(iconSizes("alert-triangle")).toEqual([32]);
    expect(iconColors("alert-triangle")).toEqual([colors.frames.warningIcon]);
    expect(styleOf(pressable("Tentar novamente"))).toMatchObject({
      borderRadius: 12,
      borderWidth: 2,
      backgroundColor: "transparent",
    });
  });

  it("Card: 12 entre os itens e título com entrelinha de 23", () => {
    render(
      <Card title="Sobre o cargo" variant={CARD_VARIANTS.FRAME}>
        {null}
      </Card>,
    );
    const card = renderer.root.find((node) => styleOf(node).gap === 12 && styleOf(node).padding === 16);
    expect(styleOf(card).borderRadius).toBe(16);
    expect(textStyle("Sobre o cargo").lineHeight).toBe(23);
  });

  it("TextField: com erro, borda de 2 que soma à altura (51 → 53), sem mudar o recuo", () => {
    render(
      <TextField
        appearance={FIELD_APPEARANCES.FRAME}
        error="Informe o nome do cargo."
        label="Nome do cargo"
        onChangeText={() => {}}
        value=""
      />,
    );
    const input = renderer.root.find((node) => node.props.onChangeText && node.props.style);
    expect(styleOf(input)).toMatchObject({
      height: 53,
      borderWidth: 2,
      borderColor: colors.frames.error,
      paddingHorizontal: 14,
      borderRadius: 12,
    });
  });

  it("StateCard: o segundo botão segue o primeiro (ARQ 02.03)", () => {
    render(
      <StateCard
        action={{ label: "Enviar arquivo", onPress: () => {}, primary: true }}
        icon="archive"
        secondaryAction={{ label: "Nova pasta", onPress: () => {} }}
        title="Esta pasta está vazia"
        tone={STATE_CARD_TONES.NEUTRAL}
        variant="frame"
      />,
    );
    for (const label of ["Enviar arquivo", "Nova pasta"]) {
      expect(styleOf(pressable(label)).borderRadius).toBe(12);
      expect(textStyle(label)).toMatchObject({ fontSize: 16, lineHeight: 20 });
    }
    expect(styleOf(pressable("Nova pasta")).borderWidth).toBe(1.5);
  });

  // AJUSTE-016 (USR 15.18 e 15.23): a seleção acompanha o campo de texto.
  describe("SelectField", () => {
    const renderField = (props) =>
      render(
        <SelectField
          label="Cargo"
          onChange={() => {}}
          options={[{ label: "Recepcionista", value: "job-title-1" }]}
          placeholder="Selecione o cargo"
          value="job-title-1"
          {...props}
        />,
      );

    it("nome cinza, campo de 51 com texto de 16 e seta de 20", () => {
      renderField({ appearance: FIELD_APPEARANCES.FRAME });

      expect(textStyle("Cargo")).toMatchObject({
        fontSize: 13,
        letterSpacing: 0,
        color: colors.palette.grey[600],
      });
      expect(styleOf(pressable("Cargo"))).toMatchObject({ height: 51, borderWidth: 1, borderRadius: 12 });
      expect(textStyle("Recepcionista")).toMatchObject({ fontSize: 16, lineHeight: 23 });
      expect(iconSizes("chevron-down")).toEqual([20]);
      expect(iconColors("chevron-down")).toEqual([colors.palette.grey[500]]);
    });

    it("com erro, borda de 2 e mensagem no vermelho do frame", () => {
      renderField({ appearance: FIELD_APPEARANCES.FRAME, error: "Escolha o cargo." });

      expect(styleOf(pressable("Cargo"))).toMatchObject({
        height: 53,
        borderWidth: 2,
        borderColor: colors.frames.error,
      });
      expect(textStyle("Escolha o cargo.").color).toBe(colors.frames.error);
    });

    it("sem a opção, continua como antes", () => {
      renderField({ error: "Escolha o cargo." });

      expect(textStyle("Cargo")).toMatchObject({ fontSize: 12, letterSpacing: 1.2 });
      expect(styleOf(pressable("Cargo"))).toMatchObject({
        height: 46,
        borderWidth: 1,
        borderColor: colors.wireframe.errorStrong,
        borderRadius: 8,
      });
      expect(iconSizes("chevron-down")).toEqual([16]);
      expect(textStyle("Escolha o cargo.").color).toBe(colors.wireframe.errorStrong);
    });
  });

  describe("TextField com highlightOnFocus (TAR 38.15)", () => {
    const focusBorder = () =>
      renderer.root.findAll((node) => node.props.testID === "field-focus-border")[0];
    const field = () =>
      renderer.root.find((node) => node.props.onChangeText && node.props.onBlur && node.props.style);

    function renderField(props) {
      render(
        <TextField
          appearance={FIELD_APPEARANCES.FRAME}
          highlightOnFocus
          label="Título"
          onChangeText={() => {}}
          value=""
          {...props}
        />,
      );
    }

    it("com foco, borda roxa de 2 por cima, sem mudar a altura; sem foco, some", () => {
      const onBlur = jest.fn();
      const onFocus = jest.fn();
      renderField({ onBlur, onFocus });
      expect(focusBorder()).toBeUndefined();

      act(() => field().props.onFocus({}));

      expect(styleOf(focusBorder())).toMatchObject({
        borderWidth: 2,
        borderColor: colors.brand.primary,
        borderRadius: 12,
      });
      expect(styleOf(field()).height).toBe(51);

      act(() => field().props.onBlur({}));

      expect(focusBorder()).toBeUndefined();
      expect(onFocus).toHaveBeenCalledTimes(1);
      expect(onBlur).toHaveBeenCalledTimes(1);
    });

    it.each([
      ["com erro", { error: "Digite um título para a tarefa." }],
      ["sem pedir o realce", { highlightOnFocus: false }],
    ])("%s, o foco não põe a borda roxa", (_case, props) => {
      renderField(props);

      act(() => field().props.onFocus({}));

      expect(focusBorder()).toBeUndefined();
    });
  });

  it("SearchFilterBar em pílula: busca de raio 12, exemplo cinza e o \"x\" de 20", () => {
    render(
      <SearchFilterBar
        appearance={SEARCH_FILTER_APPEARANCES.PILL}
        onChangeText={() => {}}
        onClear={() => {}}
        onFilterPress={() => {}}
        placeholder="Buscar cargo"
        value="Recep"
      />,
    );
    const input = renderer.root.find(
      (node) => node.props.placeholder === "Buscar cargo" && node.props.placeholderTextColor,
    );
    expect(input.props.placeholderTextColor).toBe(colors.palette.grey[500]);
    // Círculo vazado (`ic/x-circle`), como em CARG 07.09.
    expect(iconSizes("x-circle")).toEqual([20]);
    expect(iconColors("x-circle")).toEqual([colors.palette.grey[400]]);
    const field = renderer.root.find(
      (node) => node.type === "View" && styleOf(node).height === 48 && styleOf(node).flex === 1,
    );
    expect(styleOf(field).borderRadius).toBe(12);
  });

  it("folhas: check de 16 nos chips e nas caixas, e \"x\" de 20", () => {
    render(
      <FilterPanel
        applyLabel="Ver 3 cargos"
        fields={[{ key: "status", label: "Situação", options: [{ label: "Inativas", value: "inactive" }] }]}
        onApply={() => {}}
        onChange={() => {}}
        onClear={() => {}}
        onClose={() => {}}
        presentation={FILTER_PANEL_PRESENTATIONS.SHEET}
        title="Filtrar cargos"
        values={{ status: "inactive" }}
        visible
      />,
    );
    expect(iconSizes("check")).toEqual([16]);
    expect(iconSizes("x")).toEqual([20]);

    act(() =>
      renderer.update(
        <OptionSheet
          appearance={OPTION_SHEET_APPEARANCES.CHECKLIST}
          onClose={() => {}}
          onConfirm={() => {}}
          options={[{ label: "Colaborador", value: "employee" }]}
          selectedValues={["employee"]}
          title="Perfis do cargo"
          visible
        />,
      ),
    );
    expect(iconSizes("check")).toEqual([16]);
    expect(iconSizes("x")).toEqual([20]);
  });

  it("AppModal: título em #131927, texto em #4D5461, contorno de 1,5, destrutivo em #A9302D e, durante a ação, o ícone de carregando (AJUSTE-034)", async () => {
    const dialog = {
      appearance: APP_MODAL_APPEARANCES.FRAME,
      description: "Este cargo sai das listas.",
      iconBackground: colors.frames.warningSurface,
      iconColor: colors.frames.warningIcon,
      iconName: "alert-triangle",
      loadingLook: {
        iconName: "loader",
        iconColor: colors.brand.primary,
        iconBackground: colors.palette.primary[50],
      },
      primaryAction: {
        label: "Sim, inativar",
        loadingLabel: "Inativando…",
        buttonStyle: "danger",
        closeOnPress: false,
        onPress: () => new Promise(() => {}),
      },
      secondaryAction: { label: "Manter ativo" },
      title: "Inativar cargo?",
      visible: true,
    };
    render(<AppModal {...dialog} />);
    expect(textStyle("Inativar cargo?").color).toBe(colors.palette.grey[900]);
    expect(textStyle("Este cargo sai das listas.").color).toBe(colors.palette.grey[600]);
    expect(styleOf(pressable("Manter ativo")).borderWidth).toBe(1.5);
    expect(styleOf(pressable("Sim, inativar")).backgroundColor).toBe(colors.palette.red[700]);

    await act(async () => {
      pressable("Sim, inativar").props.onPress();
    });
    expect(iconColors("loader")).toEqual([colors.brand.primary]);
    expect(iconColors("alert-triangle")).toEqual([]);
    expect(texts()).toContain("Inativando…");
    expect(styleOf(pressable("Sim, inativar")).backgroundColor).toBe(colors.palette.grey[200]);
    expect(styleOf(pressable("Manter ativo"))).toMatchObject({
      opacity: 1,
      borderColor: colors.palette.grey[200],
    });
  });
});
