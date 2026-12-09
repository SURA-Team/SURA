// Faixa de sem conexão das telas de cargo (SPEC-007, T062; D8 e
// contracts/regras-do-aplicativo.md, seções 1, 3, 4 e 5).
const React = require("react");
const { act, create } = require("react-test-renderer");
const InlineAlert = require("@/components/ui/InlineAlert").default;
const JobTitleOfflineBanner = require("@/features/job-titles/components/JobTitleOfflineBanner").default;
const { JOB_TITLE_OFFLINE_MESSAGE } = require("@/features/job-titles/components/JobTitleOfflineBanner");

function render(props) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(JobTitleOfflineBanner, props));
  });
  return renderer;
}

function texts(renderer) {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

it("mostra o texto da DEC-031 q3", () => {
  const renderer = render({ onRetry: jest.fn() });

  expect(JOB_TITLE_OFFLINE_MESSAGE).toBe("Sem conexão. Verifique a internet e tente novamente.");
  expect(texts(renderer)).toContain(JOB_TITLE_OFFLINE_MESSAGE);
});

it("\"Tentar novamente\" chama a função recebida", () => {
  const onRetry = jest.fn();
  const renderer = render({ onRetry });

  const retry = renderer.root.find(
    (node) => node.props.label === "Tentar novamente" && typeof node.props.onPress === "function",
  );
  act(() => retry.props.onPress());

  expect(onRetry).toHaveBeenCalledTimes(1);
});

it("o texto é anunciado a tecnologias assistivas", () => {
  const renderer = render({ onRetry: jest.fn() });

  const alert = renderer.root.findByType(InlineAlert);
  const announced = alert.findAll(
    (node) => node.props.accessibilityLiveRegion === "polite" && node.props.accessibilityRole === "alert",
  );
  expect(announced.length).toBeGreaterThan(0);
});
