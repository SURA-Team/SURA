// Conferência com o Figma das telas de Usuários (AJUSTE-016; USR 15.09, 15.18, 15.23,
// 15.45, 16.05 e 19.10): "Voltar", campos e cartões na versão dos frames. Na transferência,
// também o título, o cartão da pessoa e a conclusão (AJUSTE-018; USR 19.10 e 19.15).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "account-admin", roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    Stack: { Screen: () => null },
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      dismissTo: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { ScrollView, StyleSheet, Text, TextInput, View } = require("react-native");
const { act, create } = require("react-test-renderer");
const Icon = require("@/components/ui/Icon").default;
const SelectField = require("@/components/ui/SelectField").default;
const PropertyManagersList =
  require("@/features/properties/components/PropertyManagersList").default;
const InvitationForm = require("@/features/users/components/InvitationForm").default;
const LockedField = require("@/features/users/components/LockedField").default;
const NewPrimaryManagersField =
  require("@/features/users/components/NewPrimaryManagersField").default;
const OptionsLoadingField = require("@/features/users/components/OptionsLoadingField").default;
const ReactivationForm = require("@/features/users/components/ReactivationForm").default;
const UsersScreenFrame = require("@/features/users/components/UsersScreenFrame").default;
const { EMPTY_INVITATION_VALUES } = require("@/features/users/invitation-form-model");
const jobTitleRoles = require("@/services/job-title-roles/job-title-roles-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const { colors, fontVariants } = require("@/theme");
const InactivateUserScreen = require("../../../app/users/[id]/inactivate").default;
const TransferUserScreen = require("../../../app/users/[id]/transfer").default;

const { grey } = colors.palette;
const ERROR_COLOR = "#B3261E";

const LABEL = {
  ...fontVariants.inter.semiBold,
  fontSize: 13,
  lineHeight: 19,
  letterSpacing: 0,
  textTransform: "uppercase",
  color: grey[600],
};
const BOX = { height: 51, paddingHorizontal: 14, borderWidth: 1, borderColor: grey[200], borderRadius: 12 };
const BOX_WITH_ERROR = { ...BOX, height: 53, borderWidth: 2, borderColor: ERROR_COLOR };
const HELP = { ...fontVariants.inter.regular, fontSize: 13, lineHeight: 19, color: grey[500] };
const ERROR_MESSAGE = { ...HELP, color: ERROR_COLOR };

const PROPERTIES = [
  {
    id: "property-1",
    name: "Hotel Batel",
    sectors: [
      {
        id: "sector-1",
        name: "Recepção",
        jobTitles: [{ id: "job-title-1", name: "Recepcionista" }],
      },
    ],
  },
];
const CHOSEN = { propertyId: "property-1", sectorId: "sector-1", jobTitleId: "job-title-1" };

let renderer;

async function render(Component, props) {
  await act(async () => {
    renderer = create(React.createElement(Component, props));
  });
  await act(async () => {});
}

const flat = (style) =>
  StyleSheet.flatten(typeof style === "function" ? style({ pressed: false }) : style) ?? {};
const textNode = (value) =>
  renderer.root.findAllByType(Text).find((node) => node.props.children === value);
const textStyle = (value) => flat(textNode(value).props.style);
const inputStyle = (label) =>
  flat(
    renderer.root
      .findAllByType(TextInput)
      .find((node) => node.props.accessibilityLabel === label).props.style,
  );
/** Caixa do campo que não é de digitar: seleção, travado ou carregando. */
const boxStyle = (label) =>
  flat(
    renderer.root.findAll(
      (node) => node.props.accessibilityLabel === label && node.props.style,
    )[0].props.style,
  );
const iconsOf = (root = renderer.root) =>
  root.findAllByType(Icon).map(({ props }) => [props.name, props.size, props.color]);

/** O cartão branco em volta do título: raio 16, borda cinza e nenhuma sombra. */
function expectFrameCard(title, description) {
  let card = textNode(title);
  while (!flat(card.props.style).borderWidth) card = card.parent;

  expect(flat(card.props.style)).toMatchObject({
    padding: 16,
    borderWidth: 1,
    borderColor: grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  });
  expect(flat(card.props.style).shadowOpacity ?? 0).toBe(0);
  expect(flat(card.props.style).elevation ?? 0).toBe(0);
  expect(textStyle(description)).toMatchObject({
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: grey[500],
  });
}

function expectFrameSelects(names) {
  const selects = renderer.root.findAllByType(SelectField);
  expect(selects.map((node) => node.props.label)).toEqual(names);
  for (const label of names) {
    expect(textStyle(label)).toMatchObject(LABEL);
    expect(boxStyle(label)).toMatchObject(BOX);
  }
}

async function chooseOption(label, value) {
  await act(async () => {
    renderer.root
      .findAllByType(SelectField)
      .find((node) => node.props.label === label)
      .props.onChange(value);
  });
}

beforeEach(() => {
  mockSession.params = { id: "user-1" };
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = undefined;
  jest.restoreAllMocks();
  resetUsersMock();
});

describe("topo das telas", () => {
  const contentStyle = () => flat(renderer.root.findByType(ScrollView).props.contentContainerStyle);
  const back = () =>
    renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Voltar para usuários" && node.props.onPress,
    )[0];

  it.each([
    ["com o título dos frames", true],
    ["com o título antigo, como em Convites pendentes", false],
  ])("%s, o Voltar tem a letra, a cor e a distância do frame", async (_case, revised) => {
    const onBack = jest.fn();
    await render(UsersScreenFrame, {
      backLabel: "Voltar para usuários",
      onBack,
      revised,
      subtitle: "Veja os dados deste usuário.",
      title: "Detalhes do usuário",
    });

    expect(textStyle("Voltar")).toMatchObject({
      ...fontVariants.inter.medium,
      fontSize: 16,
      lineHeight: 23,
      color: colors.brand.deep,
    });
    expect(iconsOf()).toEqual([["arrow-left", 20, colors.brand.deep]]);
    // Linha de 44 a 11 do cabeçalho do app, com o título 4 abaixo (USR 15.18).
    expect(flat(back().props.style)).toMatchObject({
      minHeight: 44,
      paddingTop: 13,
      paddingBottom: 8,
      gap: 6,
    });
    expect(contentStyle().paddingTop).toBe(11);
    let group = textNode("Voltar");
    while (!group.findAllByType(Text).includes(textNode("Detalhes do usuário"))) {
      group = group.parent;
    }
    expect(flat(group.props.style).gap).toBe(4);

    act(() => back().props.onPress());
    expect(onBack).toHaveBeenCalledTimes(1);
  });

  it("sem o Voltar, o conteúdo começa a 24, como na lista (USR 15.09)", async () => {
    await render(UsersScreenFrame, {
      revised: true,
      subtitle: "Veja, busque e gerencie os usuários da rede.",
      title: "Usuários",
    });

    expect(textNode("Voltar")).toBeUndefined();
    expect(contentStyle().paddingTop).toBe(24);
    expect(textStyle("Usuários")).toMatchObject({ fontSize: 22, lineHeight: 32, color: grey[900] });
  });
});

describe("Convidar (USR 15.18, 15.19, 15.23 e 19.05)", () => {
  const renderForm = (props) =>
    render(InvitationForm, {
      errors: {},
      onChange: jest.fn(),
      options: { properties: PROPERTIES },
      scope: {},
      values: { email: "novo@exemplo.com", admissionDate: "14/10/2026", ...CHOSEN },
      ...props,
    });

  it("cartão, nomes e campos são os do frame", async () => {
    await renderForm();

    expectFrameCard("Dados do convite", "Informe onde o colaborador vai trabalhar.");
    expectFrameSelects(["Propriedade", "Setor", "Cargo"]);
    for (const label of ["E-mail do colaborador", "Data de admissão"]) {
      expect(textStyle(label)).toMatchObject(LABEL);
      expect(inputStyle(label)).toMatchObject({ ...BOX, fontSize: 16, color: grey[900] });
    }
    expect(textStyle("Recepcionista")).toMatchObject({
      fontSize: 16,
      lineHeight: 23,
      color: grey[900],
    });
    expect(iconsOf()).toEqual([
      ...Array(3).fill(["chevron-down", 20, grey[500]]),
      ["calendar", 20, grey[500]],
    ]);
  });

  it("o campo com erro tem a borda de 2 e a mensagem sem negrito, no vermelho do frame", async () => {
    await renderForm({
      errors: {
        email: { message: "Informe um e-mail válido." },
        jobTitleId: { message: "Escolha o cargo." },
      },
      values: EMPTY_INVITATION_VALUES,
    });

    expect(inputStyle("E-mail do colaborador")).toMatchObject(BOX_WITH_ERROR);
    expect(boxStyle("Cargo")).toMatchObject(BOX_WITH_ERROR);
    expect(boxStyle("Setor")).toMatchObject(BOX);
    expect(textStyle("Informe um e-mail válido.")).toMatchObject(ERROR_MESSAGE);
    expect(textStyle("Escolha o cargo.")).toMatchObject(ERROR_MESSAGE);
    expect(textStyle("Selecione o cargo")).toMatchObject({ fontSize: 16, color: grey[500] });
  });

  it("travado e carregando têm o nome, a altura e os cantos dos outros campos", async () => {
    await renderForm({ optionsState: "loading", scope: { propertyId: "property-1" } });

    expect(renderer.root.findAllByType(LockedField)).toHaveLength(1);
    expect(renderer.root.findAllByType(OptionsLoadingField)).toHaveLength(2);
    for (const label of ["Propriedade", "Setor", "Cargo"]) {
      expect(textStyle(label)).toMatchObject(LABEL);
    }
    expect(
      boxStyle("Propriedade: Hotel Batel. Não pode ser mudado. Definida pela sua permissão."),
    ).toMatchObject({ ...BOX, backgroundColor: grey[100] });
    expect(textStyle("Hotel Batel")).toMatchObject({ fontSize: 16, lineHeight: 23, color: grey[600] });
    expect(textStyle("Definida pela sua permissão.")).toMatchObject(HELP);
    expect(boxStyle("Cargo: Carregando as opções…")).toMatchObject({
      height: 51,
      borderColor: grey[200],
      borderRadius: 12,
      backgroundColor: grey[200],
    });
    expect(textStyle("Carregando as opções…")).toMatchObject(HELP);
  });

  it("o campo travado com recusa também usa a borda e a mensagem do frame", async () => {
    await render(LockedField, {
      error: "Esta propriedade não está ativa.",
      label: "Propriedade",
      value: "Hotel Batel",
    });

    expect(boxStyle("Propriedade: Hotel Batel. Não pode ser mudado")).toMatchObject(BOX_WITH_ERROR);
    expect(textStyle("Esta propriedade não está ativa.")).toMatchObject(ERROR_MESSAGE);
  });
});

describe("Reativar (USR 16.05)", () => {
  it("cartão, nomes, campos e erro são os do frame", async () => {
    await render(ReactivationForm, {
      errors: { sectorId: { message: "Escolha o setor." } },
      form: { propertyId: "property-1", sectorId: "", jobTitleId: "" },
      onChange: jest.fn(),
      options: { properties: PROPERTIES },
      user: { name: "João Pereira", email: "joao@exemplo.com", status: "inactive" },
    });

    expectFrameCard(
      "Onde vai trabalhar",
      "A pessoa não volta automaticamente para onde trabalhava. Escolha onde ela vai trabalhar agora.",
    );
    for (const label of ["Propriedade", "Setor", "Cargo"]) {
      expect(textStyle(label)).toMatchObject(LABEL);
    }
    expect(boxStyle("Propriedade")).toMatchObject(BOX);
    expect(boxStyle("Setor")).toMatchObject(BOX_WITH_ERROR);
    expect(boxStyle("Cargo")).toMatchObject(BOX);
    expect(textStyle("Escolha o setor.")).toMatchObject(ERROR_MESSAGE);
  });
});

describe("Inativar (USR 15.45 e 15.57)", () => {
  it("cartão e motivo são os do frame, e o motivo cresce com o texto", async () => {
    await render(InactivateUserScreen);

    expectFrameCard("Motivo da inativação", "Informe por que o acesso está sendo encerrado.");
    expect(textStyle("Motivo")).toMatchObject(LABEL);
    expect(inputStyle("Motivo")).toMatchObject({
      minHeight: 96,
      paddingTop: 13,
      borderColor: grey[200],
      borderRadius: 12,
      fontSize: 16,
      lineHeight: 23,
    });
    expect(inputStyle("Motivo").height).toBeUndefined();
  });

  it("o novo principal usa o mesmo cartão e o vermelho do frame", async () => {
    await render(NewPrimaryManagersField, {
      blocks: [
        {
          propertyId: "property-1",
          propertyName: "Hotel Batel",
          remainingManagers: [{ id: "user-3", name: "Fernanda Lima" }],
        },
      ],
      choices: {},
      onChoose: jest.fn(),
      showErrors: true,
      userName: "João Pereira",
      verb: "inativar",
    });

    expectFrameCard(
      "Novo principal da propriedade Hotel Batel",
      "João Pereira é a principal da propriedade Hotel Batel. Escolha quem passa a ser o principal entre os responsáveis que ficam.",
    );
    const list = renderer.root.findByType(PropertyManagersList).findAllByType(View)[0];
    expect(flat(list.props.style)).toMatchObject({ borderWidth: 1, borderColor: ERROR_COLOR });
    expect(
      textStyle("Escolha o novo principal da propriedade Hotel Batel para inativar João Pereira."),
    ).toMatchObject(ERROR_MESSAGE);
  });
});

describe("Transferir (USR 19.10)", () => {
  it("os dois cartões, os campos e o nome dos perfis são os do frame", async () => {
    jest.spyOn(jobTitleRoles, "getJobTitleRoles").mockResolvedValue({
      jobTitleId: "job-title-atendente",
      roles: [],
    });
    await render(TransferUserScreen);

    expectFrameCard(
      "Onde vai trabalhar",
      "A transferência vale na hora. Ninguém no destino precisa aprovar.",
    );
    expectFrameSelects(["Propriedade", "Setor", "Cargo"]);

    for (const [label, value] of [
      ["Propriedade", "property-1"],
      ["Setor", "sector-atendimento"],
      ["Cargo", "job-title-atendente"],
    ]) {
      await chooseOption(label, value);
    }

    expectFrameCard("Perfis do novo cargo", "Confira os perfis que o colaborador vai ter no novo cargo.");
    expect(textStyle("Perfis")).toMatchObject(LABEL);
    expect(
      textStyle("Este cargo não tem perfis sugeridos. Marque ao menos um perfil."),
    ).toMatchObject(ERROR_MESSAGE);
  });

  it("título, subtítulo e cartão da pessoa têm a letra do frame", async () => {
    await render(TransferUserScreen);

    expect(textStyle("Transferir usuário")).toMatchObject({
      ...fontVariants.inter.bold,
      fontSize: 22,
      lineHeight: 32,
      color: grey[900],
    });
    expect(textStyle("Escolha onde Marina Souza vai trabalhar.")).toMatchObject({
      ...fontVariants.inter.regular,
      fontSize: 14,
      lineHeight: 20,
      color: grey[500],
    });
    expect(textStyle("Marina Souza")).toMatchObject({
      ...fontVariants.inter.bold,
      fontSize: 16,
      lineHeight: 23,
      color: colors.brand.deep,
    });
    expect(textStyle("Hoje: Gerente Financeiro · Financeiro · Sede Curitiba")).toMatchObject({
      ...fontVariants.inter.regular,
      fontSize: 13,
      lineHeight: 19,
      color: grey[600],
    });
    let card = textNode("Marina Souza");
    while (!flat(card.props.style).backgroundColor) card = card.parent;
    expect(flat(card.props.style)).toMatchObject({ paddingHorizontal: 14, paddingVertical: 12 });
  });

  it("na conclusão, o texto tem o tamanho do frame, e o título não muda", async () => {
    const user = await usersService.getUser("user-1", { roles: ["admin"] });
    jest.spyOn(usersService, "transferUser").mockResolvedValue({ user });
    await render(TransferUserScreen);
    for (const [label, value] of [
      ["Propriedade", "property-2"],
      ["Setor", "sector-financeiro"],
      ["Cargo", "job-title-gerente-financeiro"],
    ]) {
      await chooseOption(label, value);
    }
    const confirmation = () =>
      renderer.root.find((node) => node.props.primaryAction?.label === "Sim, transferir");
    await act(async () => {
      confirmation().props.primaryAction.onPress();
    });

    expect(textStyle("Transferência de Marina Souza concluída")).toMatchObject({
      ...fontVariants.inter.bold,
      fontSize: 22,
      lineHeight: 32,
    });
    expect(
      textStyle("A mudança já vale. Onde trabalhava antes fica no histórico."),
    ).toMatchObject({
      ...fontVariants.inter.regular,
      fontSize: 14,
      lineHeight: 20,
      color: grey[500],
      textAlign: "center",
    });
    expect(textNode("Transferir usuário")).toBeUndefined();
  });
});
