jest.mock("@/components/layout/AppHeader", () => "AppHeader");
jest.mock("expo-status-bar", () => ({ StatusBar: () => null }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const Dashboard = require("@/features/home/components/HomeDashboard").default;
let renderer;

function control(label) {
  return renderer.root.findAll((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function")[0];
}

function task(title) {
  return renderer.root.findAll((node) => node.props.accessibilityRole === "checkbox" && node.props.accessibilityLabel.startsWith(title) && typeof node.props.onPress === "function")[0];
}

function expectMetrics(pending, inProgress, completed, progress) {
  for (const label of [`Pendentes: ${pending}`, `Andamento: ${inProgress}`, `Concluídas: ${completed}`]) {
    expect(renderer.root.findAll((node) => node.props.accessibilityLabel === label).length).toBeGreaterThan(0);
  }
  expect(renderer.root.findAll((node) => node.props.accessibilityRole === "progressbar")[0].props.accessibilityValue.now).toBe(progress);
  expect(renderer.root.findAll((node) => node.props.accessibilityRole === "progressbar")[0].props["aria-valuenow"]).toBe(progress);
}

beforeEach(() => {
  act(() => { renderer = create(React.createElement(Dashboard, { user: { name: "Bianca Silva" } })); });
});

afterEach(() => { act(() => renderer.unmount()); });

it("atualiza os cartões, o gráfico e o estado acessível a cada toque", () => {
  expectMetrics(4, 0, 0, 0);
  act(() => task("Finalizar protótipo").props.onPress());
  expectMetrics(3, 1, 0, 0);
  expect(task("Finalizar protótipo").props.accessibilityState.checked).toBe("mixed");
  expect(task("Finalizar protótipo").props["aria-checked"]).toBe("mixed");
  act(() => task("Finalizar protótipo").props.onPress());
  expectMetrics(3, 0, 1, 25);
  expect(task("Finalizar protótipo").props.accessibilityState.checked).toBe(true);
  expect(task("Finalizar protótipo").props["aria-checked"]).toBe(true);
  act(() => task("Finalizar protótipo").props.onPress());
  expectMetrics(4, 0, 0, 0);
  expect(task("Finalizar protótipo").props.accessibilityState.checked).toBe(false);
});

it("preserva a quarta tarefa e seus indicadores ao recolher a lista", () => {
  expect(task("Revisar feedbacks")).toBeUndefined();
  act(() => control("Ver todas as 4 tarefas").props.onPress());
  act(() => task("Revisar feedbacks").props.onPress());
  act(() => task("Revisar feedbacks").props.onPress());
  expectMetrics(3, 0, 1, 25);
  act(() => control("Ver menos tarefas").props.onPress());
  expect(task("Revisar feedbacks")).toBeUndefined();
  expectMetrics(3, 0, 1, 25);
  act(() => control("Ver todas as 4 tarefas").props.onPress());
  expect(task("Revisar feedbacks").props.accessibilityState.checked).toBe(true);
});
