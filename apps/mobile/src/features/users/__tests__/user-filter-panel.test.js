// "Filtrar usuários" na folha inferior (SPEC-015, T027; USR 15.06 a 15.08;
// cenários 1.3 e 1.4).
const React = require("react");
const { StyleSheet, Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const InlineSelect = require("@/components/ui/InlineSelect").default;
const UserFilterPanel = require("../components/UserFilterPanel").default;
const { EMPTY_USER_FILTERS } = require("../user-list-model");

const PERIOD_ERROR = "A data inicial não pode ser depois da final";
const OPTIONS = {
  properties: [{ id: "property-1", name: "Hotel Batel" }],
  sectors: [{ id: "sector-1", name: "Recepção" }],
  jobTitles: [{ id: "job-title-1", name: "Recepcionista" }],
};

let renderer;
let props;

async function render(changes = {}) {
  props = { ...props, ...changes };
  await act(async () => {
    const element = React.createElement(UserFilterPanel, props);
    if (renderer) renderer.update(element);
    else renderer = create(element);
  });
}

/** Passa a pausa da edição e espera a contagem. */
const pause = () => act(async () => jest.advanceTimersByTimeAsync(300));

const textOf = (node) => [].concat(node.props.children).join("");
const texts = () => renderer.root.findAllByType(Text).map(textOf);

function pressable(label) {
  return renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      (node.props.label === label ||
        node.findAll((child) => child.type === Text && textOf(child) === label).length > 0),
  );
}

// O mais interno: os de fora, como a própria folha, também contêm o texto.
const press = (label) => act(async () => pressable(label).at(-1).props.onPress());

const select = (label) =>
  renderer.root.findAllByType(InlineSelect).find((node) => node.props.label === label);
const dateInputs = () => renderer.root.findAllByType(TextInput);
const typeDate = (index, text) => act(async () => dateInputs()[index].props.onChangeText(text));

beforeEach(async () => {
  jest.useFakeTimers();
  props = {
    visible: true,
    applied: EMPTY_USER_FILTERS,
    options: OPTIONS,
    countUsers: jest.fn(async () => 122),
    onApply: jest.fn(),
    onClose: jest.fn(),
  };
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = undefined;
  jest.useRealTimers();
});

describe("UserFilterPanel", () => {
  it("abre com todos os campos no padrão e o total da lista", async () => {
    await render();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Filtrar usuários",
        "Todos",
        "Ativo",
        "Inativo",
        "Convite pendente",
        "Cadastro pendente",
        "Todas as propriedades",
        "Todos os setores",
        "Todos os cargos",
        "De",
        "Até",
        "Limpar",
      ]),
    );
    const checked = renderer.root.findAll(
      (node) =>
        typeof node.type === "string" &&
        node.props.accessibilityRole === "radio" &&
        node.props.accessibilityState?.checked,
    );
    expect(checked).toHaveLength(1);

    await pause();
    expect(props.countUsers).toHaveBeenCalledWith({});
    expect(texts()).toContain("Ver 122 usuários");
  });

  it("conta uma vez só, depois da pausa, com todos os filtros escolhidos", async () => {
    await render();
    await pause();
    props.countUsers.mockClear().mockResolvedValue(1);

    await press("Convite pendente");
    await act(async () => select("Propriedade").props.onChange("property-1"));
    await act(async () => select("Setor").props.onChange("sector-1"));
    await act(async () => select("Cargo").props.onChange("job-title-1"));
    await typeDate(0, "01112026");
    await typeDate(1, "30112026");
    expect(props.countUsers).not.toHaveBeenCalled();
    expect(texts()).toContain("Limpar (5)");

    await pause();
    expect(props.countUsers.mock.calls).toEqual([
      [
        {
          status: "pendingInvitation",
          propertyId: "property-1",
          sectorId: "sector-1",
          jobTitleId: "job-title-1",
          createdFrom: "2026-11-01",
          createdTo: "2026-11-30",
        },
      ],
    ]);
    expect(dateInputs().map((input) => input.props.value)).toEqual(["01/11/2026", "30/11/2026"]);

    expect(props.onApply).not.toHaveBeenCalled();
    await press("Ver 1 usuário");
    expect(props.onApply).toHaveBeenCalledWith({
      statusKey: "pending-invitation",
      propertyId: "property-1",
      sectorId: "sector-1",
      jobTitleId: "job-title-1",
      createdFrom: "01/11/2026",
      createdTo: "30/11/2026",
    });
  });

  it("com o período invertido, marca as datas, não consulta e não aplica", async () => {
    await render();
    await pause();
    props.countUsers.mockClear();

    await typeDate(1, "12112026");
    await pause();
    props.countUsers.mockClear();
    await typeDate(0, "20112026");
    await pause();

    expect(texts().filter((text) => text === PERIOD_ERROR)).toHaveLength(1);
    for (const input of dateInputs()) {
      expect(StyleSheet.flatten(input.props.style)).toMatchObject({
        borderWidth: 2,
        borderColor: "#B3261E",
      });
      expect(input.props.accessibilityHint).toBe(PERIOD_ERROR);
    }
    expect(texts()).toContain("Limpar (1)");

    // O botão mantém o último total, e o toque não aplica.
    await press("Ver 122 usuários");
    expect(props.countUsers).not.toHaveBeenCalled();
    expect(props.onApply).not.toHaveBeenCalled();

    await typeDate(0, "10112026");
    expect(texts()).not.toContain(PERIOD_ERROR);
  });

  it("só recusa a data incompleta ao aplicar, no campo dela", async () => {
    await render();
    await typeDate(0, "0111");
    expect(texts()).not.toContain("Informe as datas no formato dd/mm/aaaa.");

    await press("Ver 122 usuários");
    expect(texts()).toContain("Informe as datas no formato dd/mm/aaaa.");
    expect(dateInputs().map((input) => Boolean(input.props.accessibilityHint))).toEqual([
      true,
      false,
    ]);
    expect(props.onApply).not.toHaveBeenCalled();
  });

  it("\"Limpar\" volta ao padrão sem aplicar, e reabrir descarta o que não foi aplicado", async () => {
    const applied = { ...EMPTY_USER_FILTERS, statusKey: "inactive", sectorId: "sector-1" };
    await render({ applied });
    expect(texts()).toContain("Limpar (2)");
    expect(select("Setor").props.value).toBe("sector-1");

    await press("Limpar (2)");
    expect(texts()).toContain("Limpar");
    expect(select("Setor").props.value).toBe("");
    expect(props.onApply).not.toHaveBeenCalled();

    await render({ visible: false });
    await render({ visible: true });
    expect(texts()).toContain("Limpar (2)");
  });

  it("não mostra o campo que falta nas opções; enquanto elas carregam, mostra todos", async () => {
    await render({ options: undefined });
    expect(renderer.root.findAllByType(InlineSelect)).toHaveLength(3);

    const { jobTitles: _jobTitles, ...allowed } = OPTIONS;
    await render({ options: allowed });
    expect(
      renderer.root.findAllByType(InlineSelect).map((node) => node.props.label),
    ).toEqual(["Propriedade", "Setor"]);
  });

  it("descarta a contagem antiga e, se a atual falhar, mostra \"Ver usuários\"", async () => {
    let answerFirst;
    props.countUsers = jest
      .fn()
      .mockImplementationOnce(() => new Promise((resolve) => (answerFirst = resolve)))
      .mockRejectedValueOnce(new Error("indisponível"));
    await render();
    await pause();

    await press("Ativo");
    await pause();
    await act(async () => answerFirst(122));

    expect(texts()).toContain("Ver usuários");
    expect(texts()).not.toContain("Ver 122 usuários");
  });

  it("fechada, não consulta", async () => {
    await render({ visible: false });
    await pause();

    expect(props.countUsers).not.toHaveBeenCalled();
  });
});
