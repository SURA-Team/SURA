// Formulário do convite (SPEC-015, cenários 2.1 a 2.4 e 2.6; USR 15.17 a 15.20
// e 15.23 a 15.30).
const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");

jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
const Icon = require("@/components/ui/Icon").default;
const SelectField = require("@/components/ui/SelectField").default;
const TextField = require("@/components/ui/TextField").default;
const { pickDate } = require("@/components/ui/test-support/pick-date");
const InvitationForm = require("@/features/users/components/InvitationForm").default;
const LockedField = require("@/features/users/components/LockedField").default;
const {
  EMPTY_INVITATION_VALUES,
  getInvitationErrorFeedback,
} = require("@/features/users/invitation-form-model");

const OPTIONS = Object.freeze({
  scope: {},
  properties: [
    {
      id: "property-1",
      name: "Hotel Centro",
      sectors: [
        {
          id: "sector-1",
          name: "Recepção",
          jobTitles: [
            { id: "job-title-1", name: "Recepcionista" },
            { id: "job-title-2", name: "Concierge" },
          ],
        },
        {
          id: "sector-2",
          name: "Cozinha",
          jobTitles: [{ id: "job-title-3", name: "Cozinheiro" }],
        },
      ],
    },
  ],
});

const VALUES = Object.freeze({
  ...EMPTY_INVITATION_VALUES,
  email: "novo@gmail.com",
  propertyId: "property-1",
  sectorId: "sector-1",
  jobTitleId: "job-title-1",
  admissionDate: "14/10/2026",
});

let renderer;

function render(props) {
  act(() => {
    renderer = create(
      React.createElement(InvitationForm, {
        errors: {},
        onChange: jest.fn(),
        options: OPTIONS,
        scope: {},
        values: VALUES,
        ...props,
      }),
    );
  });
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const labelsOf = (type) => renderer.root.findAllByType(type).map((node) => node.props.label);
const pressable = (label) =>
  renderer.root.findAll(
    (node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function",
  )[0];
const press = (label) => act(() => pressable(label).props.onPress());

function findLink(label) {
  return renderer.root
    .findAll((node) => node.props.accessibilityRole === "link" && node.props.onPress)
    .find((node) => node.findAllByType(Text).some((text) => text.props.children === label));
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = undefined;
});

describe("etapa única (cenário 2.1)", () => {
  it("mostra os cinco campos, sem rascunho", () => {
    render({ values: EMPTY_INVITATION_VALUES });

    expect(labelsOf(TextField)).toEqual(["E-mail do colaborador", "Data de admissão"]);
    expect(labelsOf(SelectField)).toEqual(["Propriedade", "Setor", "Cargo"]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Etapa única",
        "cerca de 1 min",
        "Dados do convite",
        "Informe onde o colaborador vai trabalhar.",
        "Selecione a propriedade",
        "Selecione o setor",
        "Selecione o cargo",
      ]),
    );
    expect(JSON.stringify(renderer.toJSON())).not.toMatch(/rascunho/i);
    expect(texts()).not.toContain("Alguns campos não podem ser mudados");
  });

  it("a data de admissão também vem do calendário, de 01/01/2000 até hoje (USR 15.18)", async () => {
    const onChange = jest.fn();
    render({ onChange });
    expect(
      renderer.root.findAllByType(Icon).filter((node) => node.props.name === "calendar"),
    ).toHaveLength(1);

    const calendar = await pickDate(
      renderer.root,
      "Abrir o calendário: Data de admissão",
      new Date(2026, 9, 5),
    );

    expect(calendar.value).toEqual(new Date(2026, 9, 14));
    expect(calendar.minimumDate).toEqual(new Date(2000, 0, 1));
    expect(calendar.maximumDate.toDateString()).toBe(new Date().toDateString());
    expect(onChange.mock.calls).toEqual([["admissionDate", "05/10/2026"]]);
  });
});

describe("campos travados pelo escopo (cenário 2.2)", () => {
  it("com a propriedade fixada, trava só a propriedade e avisa", () => {
    render({ scope: { propertyId: "property-1" } });

    const [locked, ...others] = renderer.root.findAllByType(LockedField);
    expect(others).toHaveLength(0);
    expect(locked.props).toMatchObject({ label: "Propriedade", value: "Hotel Centro" });
    expect(labelsOf(SelectField)).toEqual(["Setor", "Cargo"]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Alguns campos não podem ser mudados",
        "Você só pode convidar para a sua propriedade.",
        "Definida pela sua permissão.",
      ]),
    );
  });

  it("com o setor fixado, trava a propriedade e o setor", () => {
    render({ scope: { propertyId: "property-1", sectorId: "sector-1" } });

    expect(
      renderer.root.findAllByType(LockedField).map(({ props }) => [props.label, props.value]),
    ).toEqual([
      ["Propriedade", "Hotel Centro"],
      ["Setor", "Recepção"],
    ]);
    expect(labelsOf(SelectField)).toEqual(["Cargo"]);
    expect(texts()).toContain("Você só pode convidar para a sua propriedade e o seu setor.");
    expect(texts()).toContain("Definido pela sua permissão.");
  });

  it("mostra a recusa do servidor também no campo travado", () => {
    const message = "Este setor não está ativo na propriedade Hotel Centro. Escolha outro.";
    render({
      errors: { sectorId: { message } },
      scope: { propertyId: "property-1", sectorId: "sector-1" },
    });

    expect(texts()).toContain(message);
  });
});

describe("escolha do cargo (cenário 2.3)", () => {
  const radios = () =>
    renderer.root
      .findAll((node) => node.props.accessibilityRole === "radio" && typeof node.type === "string")
      .map((node) => node.props.accessibilityLabel);

  it("oferece só os cargos do setor, e \"Confirmar\" aplica a escolha", () => {
    const onChange = jest.fn();
    render({ onChange });
    const isExpanded = () =>
      renderer.root.find(
        (node) =>
          typeof node.type === "string" &&
          node.props.accessibilityLabel === "Cargo" &&
          node.props.accessibilityState,
      ).props.accessibilityState.expanded;
    expect(radios()).toEqual([]);
    expect(isExpanded()).toBe(false);

    press("Cargo");
    expect(radios()).toEqual(["Recepcionista", "Concierge"]);
    // O leitor de tela sabe que a folha, que é de quem chama, está aberta.
    expect(isExpanded()).toBe(true);

    press("Concierge");
    expect(onChange).not.toHaveBeenCalled();
    press("Confirmar");

    expect(onChange).toHaveBeenCalledTimes(1);
    expect(onChange).toHaveBeenCalledWith("jobTitleId", "job-title-2");
    expect(radios()).toEqual([]);
  });

  it("fechar a folha mantém o cargo", () => {
    const onChange = jest.fn();
    render({ onChange });

    press("Cargo");
    press("Concierge");
    press("Fechar");

    expect(onChange).not.toHaveBeenCalled();
    expect(radios()).toEqual([]);
  });
});

describe("erros junto ao campo (cenário 2.4)", () => {
  const CORRECTION = "Corrija os campos destacados para enviar.";

  it("mostra cada mensagem no próprio campo e o aviso de correção", () => {
    render({
      errors: {
        email: { message: "Informe um e-mail válido." },
        jobTitleId: { message: "Escolha o cargo." },
        admissionDate: { message: "Informe a data de admissão." },
      },
    });

    const errorOf = (type, label) =>
      renderer.root.findAllByType(type).find((node) => node.props.label === label).props.error;
    expect(errorOf(TextField, "E-mail do colaborador")).toBe("Informe um e-mail válido.");
    expect(errorOf(SelectField, "Cargo")).toBe("Escolha o cargo.");
    expect(errorOf(TextField, "Data de admissão")).toBe("Informe a data de admissão.");
    expect(errorOf(SelectField, "Propriedade")).toBeUndefined();
    expect(texts()).toContain(CORRECTION);
  });

  it("com um campo só, a mensagem basta", () => {
    render({ errors: { propertyId: { message: "Escolha a propriedade." } } });

    expect(texts()).toContain("Escolha a propriedade.");
    expect(texts()).not.toContain(CORRECTION);
  });
});

describe("e-mail já usado (cenário 2.6)", () => {
  const errorsOf = (code) => ({ email: getInvitationErrorFeedback({ code, status: 409 }) });

  it("com convite pendente, leva aos convites pendentes", () => {
    const onOpenPendingInvitations = jest.fn();
    render({ errors: errorsOf("USER_INVITATION_ALREADY_PENDING"), onOpenPendingInvitations });

    expect(texts()).toContain("Já existe um convite pendente para este e-mail.");
    act(() => findLink("Ver convites pendentes").props.onPress());
    expect(onOpenPendingInvitations).toHaveBeenCalledTimes(1);
  });

  it("já cadastrado, só mostra a mensagem", () => {
    render({ errors: errorsOf("USER_EMAIL_ALREADY_IN_USE") });

    expect(texts()).toContain("Este e-mail já tem uma conta no SURA.");
    expect(findLink("Ver convites pendentes")).toBeUndefined();
  });

  it("de usuário inativo, não oferece reativar sem `onReactivateInactive`", () => {
    render({ errors: errorsOf("USER_EMAIL_BELONGS_TO_INACTIVE_USER") });

    expect(texts()).toContain("Este e-mail pertence a um usuário inativo.");
    expect(texts()).toContain(
      "Para devolver o acesso, reative o usuário em vez de convidar de novo.",
    );
    expect(texts()).not.toContain("Reativar usuário");
  });

  it("com `onReactivateInactive`, a ação aparece só no e-mail de usuário inativo", () => {
    const onReactivateInactive = jest.fn();
    render({ errors: errorsOf("USER_EMAIL_BELONGS_TO_INACTIVE_USER"), onReactivateInactive });
    press("Reativar usuário");
    expect(onReactivateInactive).toHaveBeenCalledTimes(1);

    act(() => renderer.unmount());
    render({ errors: errorsOf("USER_EMAIL_ALREADY_IN_USE"), onReactivateInactive });
    expect(texts()).not.toContain("Reativar usuário");
  });
});

// TASK-USER-019 e seção 5.6 da especificação de UX/UI de Usuários.
describe("cargo sem perfil", () => {
  const errors = { jobTitleId: getInvitationErrorFeedback({ code: "JOB_TITLE_WITHOUT_ROLES" }) };

  it("mostra a recusa junto ao cargo e mantém os dados", () => {
    render({ errors });

    expect(texts()).toContain(errors.jobTitleId.message);
    expect(JSON.stringify(renderer.toJSON())).toContain("novo@gmail.com");
  });

  it("oferece \"Vincular perfis ao cargo\" a quem pode gravar os perfis", () => {
    const onOpenJobTitleRoles = jest.fn();
    render({ errors, onOpenJobTitleRoles });

    act(() => findLink("Vincular perfis ao cargo").props.onPress());
    expect(onOpenJobTitleRoles).toHaveBeenCalledTimes(1);
  });

  it("não mostra o link sem a permissão", () => {
    render({ errors });

    expect(findLink("Vincular perfis ao cargo")).toBeUndefined();
  });
});
