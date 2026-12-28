// Bloco "Histórico recente" dos detalhes (SPEC-012, T054; história 3, cenários
// 3.1 e 3.3; HIST 12.01 a 12.06). O bloco no detalhe da propriedade, com a
// permissão, está em `property-details-screen.test.js`.
const React = require("react");
const { act, create } = require("react-test-renderer");
const Button = require("@/components/ui/Button").default;
const { HISTORY_SUBJECTS, describeRecentMoment } = require("../history-presentation");
const HistoryEventIcon = require("../components/HistoryEventIcon").default;
const RecentHistory = require("../components/RecentHistory").default;

const { PROPERTY, SECTOR, JOB_TITLE } = HISTORY_SUBJECTS;
const NOW = new Date(2026, 7, 14, 18, 0);

let renderer;

function entry(id, overrides = {}) {
  return {
    id,
    occurredAt: new Date(2026, 7, 14, 14, 32).toISOString(),
    action: "updated",
    actor: { id: "user-1", name: "Julio Souza" },
    changes: [{ field: "phone", previousValue: "1", newValue: "2" }],
    reason: null,
    ...overrides,
  };
}

function render(props) {
  act(() => {
    renderer = create(
      React.createElement(RecentHistory, {
        subject: PROPERTY,
        onRetry: jest.fn(),
        onShowAll: jest.fn(),
        ...props,
      }),
    );
  });
}

function texts() {
  return renderer.root
    .findAll((node) => node.type === "Text" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function showAllButtons() {
  return renderer.root.findAll(
    (node) => node.type === Button && node.props.label === "Ver histórico completo",
  );
}

beforeEach(() => {
  jest.useFakeTimers({ now: NOW });
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.useRealTimers();
});

describe("RecentHistory", () => {
  it("mostra cada item com o título, quem fez e quando (HIST 12.01)", () => {
    render({
      entries: [
        entry("1"),
        entry("2", {
          occurredAt: new Date(2026, 7, 13, 16, 45).toISOString(),
          changes: [{ field: "photoFileId", previousValue: "f1", newValue: "f2" }],
        }),
        entry("3", {
          occurredAt: new Date(2026, 7, 12, 10, 0).toISOString(),
          action: "created",
          changes: [],
        }),
      ],
    });

    expect(texts()).toEqual([
      "Histórico recente",
      "Últimas mudanças.",
      "Julio Souza editou o contato",
      "Julio Souza · 14:32",
      "Julio Souza trocou a foto da propriedade",
      "Julio Souza · Ontem, 16:45",
      "Julio Souza cadastrou a propriedade",
      "Julio Souza · 12/08/2026",
      "Ver histórico completo",
    ]);
    expect(renderer.root.findAllByType(HistoryEventIcon).map((icon) => icon.props.name)).toEqual([
      "pencil",
      "image",
      "plus",
    ]);
  });

  it("mostra no máximo 5 itens, na ordem recebida, e não abre as mudanças nem o motivo", () => {
    render({
      entries: Array.from({ length: 7 }, (_, index) =>
        entry(`${index}`, {
          actor: { id: `u${index}`, name: `Pessoa ${index}` },
          reason: "Motivo digitado",
        }),
      ),
    });

    const shown = texts();
    expect(shown.filter((text) => text.endsWith("editou o contato"))).toEqual(
      [0, 1, 2, 3, 4].map((index) => `Pessoa ${index} editou o contato`),
    );
    expect(shown.join(" ")).not.toContain("Motivo");
    expect(shown).not.toContain("Ver o que mudou");
  });

  it("\"Ver histórico completo\" leva em 1 toque (SC-002)", () => {
    const onShowAll = jest.fn();
    render({ entries: [entry("1")], onShowAll });

    act(() => showAllButtons()[0].props.onPress());

    expect(onShowAll).toHaveBeenCalledTimes(1);
  });

  it("só com o cadastro, mostra o item dele (cenário 3.3)", () => {
    render({ entries: [entry("1", { action: "created", changes: [] })] });

    expect(texts()).toContain("Julio Souza cadastrou a propriedade");
    expect(showAllButtons()).toHaveLength(1);
  });

  it("vazio, mostra a frase do HIST 12.04, sem o botão (cenário 3.3)", () => {
    render({ entries: [] });

    expect(texts()).toEqual([
      "Histórico recente",
      "Últimas mudanças.",
      "Nenhuma alteração registrada ainda.",
    ]);
  });

  it("carregando, mostra o esqueleto do HIST 12.05, sem erro nem botão", () => {
    render({ entries: undefined, isLoading: true });

    expect(texts()).toEqual(["Histórico recente", "Últimas mudanças."]);
    expect(
      renderer.root.findAll(
        (node) => node.type === "View" && node.props.accessibilityRole === "progressbar",
      ),
    ).toHaveLength(1);
  });

  it("sem os itens, mostra o erro do HIST 12.06, com nova tentativa", () => {
    const onRetry = jest.fn();
    render({ entries: undefined, onRetry });

    expect(texts()).toEqual([
      "Histórico recente",
      "Últimas mudanças.",
      "Não foi possível carregar o histórico recente.",
      "Tentar novamente",
    ]);

    act(() =>
      renderer.root
        .find((node) => node.props.accessibilityRole === "button" && node.props.onPress)
        .props.onPress(),
    );
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});

describe("describeRecentMoment", () => {
  it.each([
    [PROPERTY, "Julio Souza · 14:32"],
    [SECTOR, "Julio Souza · Hoje, 14:32"],
    [JOB_TITLE, "Julio Souza · Hoje, 14:32"],
  ])("de hoje, em %s: %s (HIST 12.01 a 12.03)", (subject, text) => {
    expect(describeRecentMoment(entry("1"), subject, NOW)).toBe(text);
  });

  it("sem o nome de quem fez, diz que está indisponível (FR-014)", () => {
    expect(describeRecentMoment(entry("1", { actor: { id: "u1", name: null } }), PROPERTY, NOW)).toBe(
      "Nome indisponível no momento · 14:32",
    );
  });
});
