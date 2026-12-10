// Origem da tarefa no formulário (SPEC-035, T087; frame 35.15). Nesta spec ela
// é só informativa: abrir a mensagem é da história 5 da SPEC-030 (DEC-034).
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Pressable, Text } = require("react-native");
const TaskSourceLink = require("@/features/tasks/components/TaskSourceLink").default;
const { TASK_SOURCE_TEXTS } = require("@/features/tasks/components/TaskSourceLink");

const SOURCE = Object.freeze({ type: "chatMessage", conversationId: "conv-7", messageId: "msg-42" });

function render(props) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(TaskSourceLink, props));
  });
  return renderer;
}

it("mostra a mensagem de origem do Chat", () => {
  const renderer = render({ source: SOURCE });

  const texts = renderer.root.findAllByType(Text).map((node) => node.props.children);
  expect(texts).toEqual([TASK_SOURCE_TEXTS.title, TASK_SOURCE_TEXTS.detail]);
  expect(texts).toEqual(["Mensagem de origem", "Mensagem do Chat"]);
  expect(renderer.root.findByProps({ testID: "task-source" }).props.accessibilityLabel).toBe(
    "Mensagem de origem: Mensagem do Chat",
  );
});

it("não abre a conversa nesta spec", () => {
  const renderer = render({ source: SOURCE });

  expect(renderer.root.findAllByType(Pressable)).toHaveLength(0);
});

it("não mostra os identificadores da conversa e da mensagem", () => {
  const renderer = render({ source: SOURCE });

  const shown = renderer.root.findAllByType(Text).map((node) => node.props.children).join(" ");
  expect(shown).not.toContain("conv-7");
  expect(shown).not.toContain("msg-42");
});

it("sem origem, não mostra nada", () => {
  expect(render({ source: null }).toJSON()).toBeNull();
});
