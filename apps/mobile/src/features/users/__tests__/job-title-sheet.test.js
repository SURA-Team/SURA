// Escolha do cargo do convite (SPEC-015, cenário 2.3; USR 15.20; DEC-072 q4).
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const JobTitleSheet = require("@/features/users/components/JobTitleSheet").default;

const OPTIONS = Object.freeze([
  { label: "Concierge", value: "job-concierge" },
  { label: "Recepcionista", value: "job-recepcionista" },
]);

let renderer;
let props;

function render(overrides = {}) {
  props = {
    visible: true,
    options: OPTIONS,
    value: "job-recepcionista",
    propertyName: "Hotel Batel",
    sectorName: "Recepção",
    onConfirm: jest.fn(),
    onClose: jest.fn(),
    ...overrides,
  };
  act(() => {
    renderer = create(React.createElement(JobTitleSheet, props));
  });
}

function update(overrides) {
  props = { ...props, ...overrides };
  act(() => renderer.update(React.createElement(JobTitleSheet, props)));
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const pressable = (label) =>
  renderer.root.findAll(
    (node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function",
  )[0];
const press = (label) => act(() => pressable(label).props.onPress());
const checkedOptions = () =>
  OPTIONS.filter(({ label }) => pressable(label).props.accessibilityState.checked).map(
    ({ label }) => label,
  );

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = undefined;
});

describe("JobTitleSheet", () => {
  it("mostra só os cargos recebidos, com o setor, a propriedade e o atual marcado", () => {
    render();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Cargo",
        "Cargos do setor Recepção na propriedade Hotel Batel",
        "Só aparecem cargos ativos do setor escolhido.",
        "Confirmar",
      ]),
    );
    const radios = renderer.root.findAll(
      (node) => node.props.accessibilityRole === "radio" && typeof node.type === "string",
    );
    expect(radios.map((node) => node.props.accessibilityLabel)).toEqual([
      "Concierge",
      "Recepcionista",
    ]);
    expect(checkedOptions()).toEqual(["Recepcionista"]);
  });

  it("marcar um cargo não aplica; \"Confirmar\" aplica", () => {
    render();

    press("Concierge");
    expect(checkedOptions()).toEqual(["Concierge"]);
    expect(props.onConfirm).not.toHaveBeenCalled();

    press("Confirmar");
    expect(props.onConfirm).toHaveBeenCalledTimes(1);
    expect(props.onConfirm).toHaveBeenCalledWith("job-concierge");
  });

  it("fechar não muda o cargo e descarta o que foi marcado", () => {
    render();

    press("Concierge");
    press("Fechar");
    expect(props.onClose).toHaveBeenCalledTimes(1);
    expect(props.onConfirm).not.toHaveBeenCalled();

    update({ visible: false });
    update({ visible: true });
    expect(checkedOptions()).toEqual(["Recepcionista"]);
  });

  it("sem cargo marcado, \"Confirmar\" fica desabilitado", () => {
    render({ value: undefined });
    expect(pressable("Confirmar").props.disabled).toBe(true);

    press("Recepcionista");
    expect(pressable("Confirmar").props.disabled).toBe(false);
  });

  it("sem setor escolhido, pede o setor e não deixa confirmar", () => {
    render({ options: [], value: undefined, propertyName: undefined, sectorName: undefined });

    expect(texts()).toContain("Escolha o setor primeiro");
    expect(pressable("Confirmar").props.disabled).toBe(true);
  });

  it("com um setor sem cargo ativo, diz que não há opção", () => {
    render({ options: [], value: undefined });

    expect(texts()).toContain("Nenhuma opção disponível");
  });
});
