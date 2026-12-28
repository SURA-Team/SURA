// Aviso curto no rodapé (toast), criado para o "Cargo inativado." do CARG 07.38
// (resposta da UX/UI de 2026-12-10).
const React = require("react");
const { act, create } = require("react-test-renderer");
const Toast = require("@/components/ui/Toast").default;
const { TOAST_DURATION_MS } = require("@/components/ui/Toast");

let renderer;

function render(props) {
  act(() => {
    renderer = create(React.createElement(Toast, props));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

beforeEach(() => jest.useFakeTimers());

afterEach(() => {
  act(() => renderer?.unmount());
  jest.useRealTimers();
});

it("mostra o texto e o anuncia a tecnologias assistivas", () => {
  render({ message: "Cargo inativado.", onHide: jest.fn() });

  expect(texts()).toContain("Cargo inativado.");
  expect(
    renderer.root.findAll(
      (node) =>
        node.props.accessibilityRole === "alert" && node.props.accessibilityLiveRegion === "polite",
    ),
  ).not.toHaveLength(0);
});

it("some sozinho: chama `onHide` quando o tempo acaba", () => {
  const onHide = jest.fn();
  render({ message: "Cargo inativado.", onHide });

  act(() => jest.advanceTimersByTime(TOAST_DURATION_MS - 1));
  expect(onHide).not.toHaveBeenCalled();
  act(() => jest.advanceTimersByTime(1));
  expect(onHide).toHaveBeenCalledTimes(1);
});

it("sem texto, não aparece", () => {
  render({ message: null, onHide: jest.fn() });

  expect(renderer.toJSON()).toBeNull();
});
