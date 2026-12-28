// Item de Minhas tarefas e selo de status (SPEC-036, T030; TAR 36.01 a 36.04 e
// 36.09).
const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const Avatar = require("@/components/ui/Avatar").default;
const Icon = require("@/components/ui/Icon").default;
const TaskListItem = require("@/features/tasks/components/TaskListItem").default;
const TaskStatusBadge = require("@/features/tasks/components/TaskStatusBadge").default;
const { TASK_BADGES } = require("@/features/tasks/my-tasks-model");
const { TASK_BOXES } = require("@/services/tasks/tasks-service");
const { colors } = require("@/theme");

const PERSON = { id: "user-3", name: "Roberto Lima" };
const ITEM = {
  id: "t-1",
  title: "Trocar lâmpada do quarto 204",
  status: "todo",
  reminder: false,
  returned: false,
  overdue: false,
  version: 1,
  dueGroup: "noDueDate",
};

let renderer;

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

const renderItem = (item, props = {}) =>
  render(
    React.createElement(TaskListItem, {
      box: TASK_BOXES.RECEIVED,
      item: { ...ITEM, ...item },
      ...props,
    }),
  );
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const textNode = (label) =>
  renderer.root.findAllByType(Text).find((node) => node.props.children === label);
const styleOf = (node) => StyleSheet.flatten(node.props.style);
const iconNames = () => renderer.root.findAllByType(Icon).map((node) => node.props.name);
const row = () =>
  renderer.root.findAll(
    (node) => node.props.accessibilityRole === "button" && Boolean(node.props.onPress),
  )[0];
const circle = () => renderer.root.findAll((node) => node.props.testID === "task-circle")[0];

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("TaskListItem", () => {
  it("mostra o título, o prazo e a pessoa, sem foto, e abre a tarefa ao toque", () => {
    const onPress = jest.fn();
    renderItem({ createdBy: PERSON }, { onPress });

    expect(texts()).toEqual([ITEM.title, "Sem prazo", "De Roberto Lima"]);
    expect(renderer.root.findAllByType(Avatar)).toHaveLength(0);

    expect(row().props.accessibilityLabel).toBe(`${ITEM.title}, Sem prazo, De Roberto Lima`);
    act(() => row().props.onPress());
    expect(onPress).toHaveBeenCalledWith(expect.objectContaining({ id: "t-1" }));
  });

  it("marca a atrasada pelo texto e pela cor", () => {
    renderItem({ overdue: true, dueGroup: "overdue", dueDate: "2020-01-06", dueTime: "18:00" });

    const label = textNode("Atrasada · seg, 06/01/2020, 18:00");
    expect(styleOf(label).color).toBe(colors.tasks.overdue);
    expect(renderer.root.findAllByType(Icon)[0].props.color).toBe(colors.tasks.overdue);
  });

  it("mostra o selo Em andamento, também no nome acessível", () => {
    renderItem({ status: "inProgress" });

    expect(renderer.root.findByType(TaskStatusBadge).props.badge).toBe(TASK_BADGES.IN_PROGRESS);
    expect(texts()).toContain("Em andamento");
    expect(row().props.accessibilityLabel).toContain("Em andamento");
  });

  it("a devolvida mostra o selo e quem devolveu", () => {
    renderItem({ returned: true, returnedBy: PERSON }, { box: TASK_BOXES.SENT });

    expect(texts()).toEqual([ITEM.title, "Sem prazo", "Devolvida", "Devolvida por Roberto Lima"]);
  });

  it("a concluída fica riscada, com a data da conclusão, e mantém a marca de devolvida", () => {
    renderItem(
      { status: "done", returned: true, completedAt: new Date(2020, 11, 1, 9, 5).toISOString() },
      { box: TASK_BOXES.SENT },
    );

    expect(styleOf(textNode(ITEM.title)).textDecorationLine).toBe("line-through");
    expect(texts()).toContain("Concluída 01/12/2020, 09:05");
    expect(texts()).toContain("Devolvida");
    expect(iconNames()).toEqual(["check-circle-fill", "check-circle", "chevron-right"]);
  });

  it("sem conexão, o círculo fica esmaecido", () => {
    renderItem({});
    expect(styleOf(circle()).opacity).toBeUndefined();
    act(() => renderer.unmount());

    renderItem({}, { isOffline: true });
    expect(styleOf(circle()).opacity).toBe(0.35);
  });
});

describe("círculo", () => {
  it("com onComplete, é um botão com o nome da tarefa, fora da área que a abre", () => {
    const onComplete = jest.fn();
    const onPress = jest.fn();
    renderItem({}, { onComplete, onPress });

    expect(circle().props.accessibilityLabel).toBe(`Concluir ${ITEM.title}`);
    act(() => circle().props.onPress());
    expect(onComplete).toHaveBeenCalledWith(expect.objectContaining({ id: "t-1", version: 1 }));
    expect(onPress).not.toHaveBeenCalled();
  });

  it.each([["isOffline"], ["isCompleting"]])("fica indisponível com %s", (name) => {
    renderItem({}, { onComplete: jest.fn(), [name]: true });

    expect(circle().props.disabled).toBe(true);
  });

  it("na concluída, não faz nada", () => {
    renderItem({ status: "done" }, { onComplete: jest.fn() });

    expect(circle().props.onPress).toBeUndefined();
  });

  it("a recém-concluída diz Concluída agora (TAR 36.10)", () => {
    renderItem(
      { status: "done", completedAt: new Date(2020, 11, 1, 9, 5).toISOString() },
      { isJustCompleted: true },
    );

    expect(texts()).toContain("Concluída agora");
    expect(styleOf(textNode(ITEM.title)).textDecorationLine).toBe("line-through");
  });
});

describe("TaskStatusBadge", () => {
  it.each([
    [TASK_BADGES.TODO, "A fazer"],
    [TASK_BADGES.IN_PROGRESS, "Em andamento"],
    [TASK_BADGES.DONE, "Concluída"],
    [TASK_BADGES.RETURNED, "Devolvida"],
    [TASK_BADGES.OVERDUE, "Atrasada"],
  ])("mostra o selo %s", (badge, label) => {
    render(React.createElement(TaskStatusBadge, { badge }));

    expect(texts()).toEqual([label]);
  });

  it("sem selo, não mostra nada", () => {
    render(React.createElement(TaskStatusBadge, { badge: null }));

    expect(renderer.toJSON()).toBeNull();
  });
});
