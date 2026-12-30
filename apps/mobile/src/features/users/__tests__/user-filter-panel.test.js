// "Filtrar usuários" na folha inferior (SPEC-015, T027; USR 15.06 a 15.08;
// cenários 1.3 e 1.4).
const React = require("react");
const { StyleSheet, Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const Icon = require("@/components/ui/Icon").default;
const InlineSelect = require("@/components/ui/InlineSelect").default;
const { pickDate } = require("@/components/ui/test-support/pick-date");
const OptionsLoadingField = require("../components/OptionsLoadingField").default;
const UserFilterPanel = require("../components/UserFilterPanel").default;
const { OPTIONS_STATE } = require("../structure-options-state");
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

  it("o ícone de calendário preenche as duas datas (USR 15.06)", async () => {
    await render();
    const icons = renderer.root
      .findAllByType(Icon)
      .filter((node) => node.props.name === "calendar");
    expect(icons).toHaveLength(2);

    await pickDate(renderer.root, "Abrir o calendário: Data de cadastro, de", new Date(2026, 10, 1));
    await pickDate(renderer.root, "Abrir o calendário: Data de cadastro, até", new Date(2026, 10, 30));

    expect(dateInputs().map((input) => input.props.value)).toEqual(["01/11/2026", "30/11/2026"]);
    expect(texts()).toContain("Limpar (1)");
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

  it("com as opções carregando, mostra o esqueleto da propriedade e esmaece setor e cargo (USR 19.01)", async () => {
    await render({ options: undefined, optionsState: OPTIONS_STATE.LOADING });

    expect(renderer.root.findAllByType(InlineSelect)).toHaveLength(0);
    expect(renderer.root.findAllByType(OptionsLoadingField)).toHaveLength(1);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Carregando as opções…",
        "Todos os setores",
        "Todos os cargos",
        "Ver 122 usuários",
      ]),
    );
    // Situação e período continuam valendo.
    await press("Ativo");
    expect(dateInputs()).toHaveLength(2);
  });

  it("com erro nas opções, mostra o alerta do USR 19.03 com os campos indisponíveis, sem cadeado", async () => {
    const onRetryOptions = jest.fn();
    await render({ options: undefined, optionsState: OPTIONS_STATE.UNAVAILABLE, onRetryOptions });

    expect(texts()).toContain(
      "Não foi possível carregar propriedades, setores e cargos. Os filtros de situação e data continuam funcionando.",
    );
    expect(texts().filter((text) => text === "Indisponível")).toHaveLength(3);
    expect(renderer.root.findAll((node) => node.props.name === "lock")).toHaveLength(0);

    await press("Tentar novamente");
    expect(onRetryOptions).toHaveBeenCalledTimes(1);
  });

  it("sem internet, mostra o aviso do USR 19.04", async () => {
    const onRetryOptions = jest.fn();
    await render({ options: undefined, optionsState: OPTIONS_STATE.OFFLINE, onRetryOptions });

    expect(texts()).toContain("Sem internet. As opções voltam quando a internet voltar.");
    expect(texts().filter((text) => text === "Indisponível")).toHaveLength(3);
    await press("Tentar novamente");
    expect(onRetryOptions).toHaveBeenCalledTimes(1);
  });

  it("sem permissão para as opções, não oferece propriedade, setor e cargo (DEC-114 q8)", async () => {
    await render({ options: undefined, optionsState: OPTIONS_STATE.FORBIDDEN });

    expect(renderer.root.findAllByType(InlineSelect)).toHaveLength(0);
    expect(texts()).not.toContain("Indisponível");
    expect(dateInputs()).toHaveLength(2);
  });

  it("com a árvore, restringe setor e cargo ao que está acima e mostra as dicas do USR 19.02", async () => {
    const tree = [
      {
        id: "property-1",
        name: "Hotel Batel",
        sectors: [{ id: "sector-1", name: "Recepção", jobTitles: [OPTIONS.jobTitles[0]] }],
      },
      {
        id: "property-2",
        name: "Hotel Centro",
        sectors: [
          { id: "sector-2", name: "Cozinha", jobTitles: [{ id: "job-title-2", name: "Cozinheiro" }] },
        ],
      },
    ];
    await render({
      options: {
        properties: tree.map(({ id, name }) => ({ id, name })),
        sectors: [OPTIONS.sectors[0], { id: "sector-2", name: "Cozinha" }],
        jobTitles: [OPTIONS.jobTitles[0], { id: "job-title-2", name: "Cozinheiro" }],
        tree,
      },
    });

    expect(select("Propriedade").props.hint).toBe("Só propriedades ativas que você pode ver.");
    await act(async () => select("Propriedade").props.onChange("property-2"));
    expect(select("Setor").props.hint).toBe("Setores do Hotel Centro.");
    expect(select("Setor").props.options.map((option) => option.label)).toEqual([
      "Todos os setores",
      "Cozinha",
    ]);

    await act(async () => select("Setor").props.onChange("sector-2"));
    expect(select("Cargo").props.hint).toBe("Cargos da Cozinha.");
    expect(select("Cargo").props.options.map((option) => option.label)).toEqual([
      "Todos os cargos",
      "Cozinheiro",
    ]);

    // Trocar a propriedade solta o setor e o cargo que não são dela.
    await act(async () => select("Propriedade").props.onChange("property-1"));
    expect(select("Setor").props.value).toBe("");
    expect(select("Cargo").props.value).toBe("");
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

  it("as setas de Propriedade, Setor e Cargo têm 20, também indisponíveis (AJUSTE-033)", async () => {
    const arrows = () =>
      renderer.root
        .findAllByType(Icon)
        .filter((node) => node.props.name === "chevron-down")
        .map((node) => node.props.size);
    await render();
    expect(arrows()).toEqual([20, 20, 20]);

    await render({ options: undefined, optionsState: OPTIONS_STATE.UNAVAILABLE });
    expect(arrows()).toEqual([20, 20, 20]);
  });

  it("fechada, não consulta", async () => {
    await render({ visible: false });
    await pause();

    expect(props.countUsers).not.toHaveBeenCalled();
  });
});
