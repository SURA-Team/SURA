// Faixa de sem conexão das telas de cargo (SPEC-007, T062; D8; DEC-096 q3 e
// contracts/regras-do-aplicativo.md, seções 1, 3, 4 e 5).
const React = require("react");
const { act, create } = require("react-test-renderer");
const JobTitleOfflineBanner = require("@/features/job-titles/components/JobTitleOfflineBanner").default;
const { JOB_TITLE_OFFLINE_MESSAGES } = require("@/features/job-titles/components/JobTitleOfflineBanner");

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

it("cada tela tem o texto do seu frame (CARG 07.13, 07.26, 07.34 e 07.42; DEC-096 q3)", () => {
  expect(JOB_TITLE_OFFLINE_MESSAGES).toEqual({
    list: "Sem internet. Sua busca continua aqui.",
    form: "Sem internet. O rascunho continua salvo. Você pode cadastrar quando a internet voltar.",
    detail: "Sem internet. Você está vendo os últimos dados carregados.",
    inactivation: "Sem internet. Não foi possível inativar e nada foi alterado.",
  });
  const renderer = render({ message: JOB_TITLE_OFFLINE_MESSAGES.detail, onRetry: jest.fn() });

  expect(texts(renderer)).toContain(JOB_TITLE_OFFLINE_MESSAGES.detail);
});

it("sem `onRetry`, a faixa não tem Tentar novamente (CARG 07.26)", () => {
  const renderer = render({ message: JOB_TITLE_OFFLINE_MESSAGES.form });

  expect(texts(renderer)).toContain(JOB_TITLE_OFFLINE_MESSAGES.form);
  expect(renderer.root.findAll((node) => node.props.label === "Tentar novamente")).toHaveLength(0);
});

it("\"Tentar novamente\" chama a função recebida", () => {
  const onRetry = jest.fn();
  const renderer = render({ message: JOB_TITLE_OFFLINE_MESSAGES.list, onRetry });

  const retry = renderer.root.find(
    (node) => node.props.label === "Tentar novamente" && typeof node.props.onPress === "function",
  );
  act(() => retry.props.onPress());

  expect(onRetry).toHaveBeenCalledTimes(1);
});

it("o texto é anunciado a tecnologias assistivas", () => {
  const renderer = render({ message: JOB_TITLE_OFFLINE_MESSAGES.list, onRetry: jest.fn() });

  const announced = renderer.root.findAll(
    (node) => node.props.accessibilityLiveRegion === "polite" && node.props.accessibilityRole === "alert",
  );
  expect(announced.length).toBeGreaterThan(0);
});
