// Aviso flutuante das tarefas com ação opcional (SPEC-036, T078; TAR 36.10). Sem
// ação, o aviso da criação (SPEC-035) e o do Chat continuam iguais.
const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const Icon = require("@/components/ui/Icon").default;
const { FLOATING_NOTICE_TONES, FloatingNotice } = require("@/features/chat/components/ChatParts");
const TaskNoticeHost = require("@/features/tasks/components/TaskNoticeHost").default;
const {
  clearTaskNotice,
  currentTaskNotice,
  LIST_NOTICE_OPTIONS,
  showTaskNotice,
} = require("@/features/tasks/task-notice");

const DURATION_MS = 4000;

let renderer;

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const actions = () => renderer.root.findAll((node) => Boolean(node.props.onPress));
const container = () =>
  renderer.root.findAll((node) => node.props.accessibilityRole === "alert")[0];

beforeEach(() => jest.useFakeTimers());

afterEach(() => {
  act(() => clearTaskNotice());
  act(() => renderer?.unmount());
  renderer = null;
  jest.useRealTimers();
});

describe("aviso das tarefas", () => {
  it("a ação aparece, é chamada uma vez e fecha o aviso", () => {
    const onPress = jest.fn();
    const onHide = jest.fn();
    render(React.createElement(TaskNoticeHost));
    act(() =>
      showTaskNotice("Tarefa concluída.", { action: { label: "Desfazer", onPress }, onHide }),
    );
    expect(texts()).toEqual(["Tarefa concluída.", "Desfazer"]);

    const { onPress: press } = actions()[0].props;
    act(() => {
      press();
      press();
    });

    expect(onPress).toHaveBeenCalledTimes(1);
    expect(currentTaskNotice()).toBeNull();
    expect(renderer.toJSON()).toBeNull();
    // Fechado pela ação, o aviso não conta como tempo esgotado.
    act(() => jest.advanceTimersByTime(DURATION_MS));
    expect(onHide).not.toHaveBeenCalled();
  });

  it("some sozinho e avisa quem o mostrou", () => {
    const onHide = jest.fn();
    render(React.createElement(TaskNoticeHost));
    act(() => showTaskNotice("Tarefa concluída.", { onHide }));

    act(() => jest.advanceTimersByTime(DURATION_MS - 1));
    expect(onHide).not.toHaveBeenCalled();
    act(() => jest.advanceTimersByTime(1));

    expect(onHide).toHaveBeenCalledTimes(1);
    expect(renderer.toJSON()).toBeNull();
  });

  it("um aviso novo com o mesmo texto toma o lugar do anterior e recomeça o tempo", () => {
    const first = jest.fn();
    const second = jest.fn();
    render(React.createElement(TaskNoticeHost));
    act(() => showTaskNotice("Tarefa concluída.", { onHide: first }));
    act(() => jest.advanceTimersByTime(DURATION_MS - 1000));
    act(() => showTaskNotice("Tarefa concluída.", { onHide: second }));
    expect(first).toHaveBeenCalledTimes(1);

    act(() => jest.advanceTimersByTime(DURATION_MS - 1));
    expect(second).not.toHaveBeenCalled();
    act(() => jest.advanceTimersByTime(1));
    expect(second).toHaveBeenCalledTimes(1);
  });

  it("fica acima da barra de ação quando a tela informa a distância", () => {
    render(React.createElement(TaskNoticeHost));
    act(() => showTaskNotice("Tarefa concluída.", { bottom: 89 }));

    expect(StyleSheet.flatten(container().props.style).bottom).toBe(89);
  });

  it("sem ação, o aviso da criação continua igual ao do Chat", () => {
    render(React.createElement(TaskNoticeHost));
    act(() => showTaskNotice("Lembrete criado."));
    const fromTasks = JSON.stringify(renderer.toJSON());
    expect(actions()).toHaveLength(0);
    expect(container().props.pointerEvents).toBe("none");
    expect(StyleSheet.flatten(container().props.style).bottom).toBe(12);
    act(() => renderer.unmount());

    render(React.createElement(FloatingNotice, { message: "Lembrete criado.", onHide: () => {} }));
    expect(JSON.stringify(renderer.toJSON())).toBe(fromTasks);
  });

  it("na volta para a lista, tem o destaque do aviso com ação (TAR 36.23 e 36.26)", () => {
    render(React.createElement(TaskNoticeHost));
    act(() => showTaskNotice("Lembrete excluído.", LIST_NOTICE_OPTIONS));

    expect(actions()).toHaveLength(0);
    expect(container().props.pointerEvents).toBe("none");
    expect(StyleSheet.flatten(container().props.style)).toMatchObject({ bottom: 89, elevation: 6 });
    expect(renderer.root.findByType(Icon).props.size).toBe(20);
  });

  it("o tom de atenção troca o ícone de sucesso", () => {
    render(
      React.createElement(FloatingNotice, {
        message: "Esta tarefa não está mais disponível.",
        tone: FLOATING_NOTICE_TONES.ATTENTION,
      }),
    );

    expect(renderer.root.findByType(Icon).props.name).toBe("alert-triangle");
  });
});
