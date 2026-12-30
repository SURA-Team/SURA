// "Nova pasta" e "Renomear pasta" com o teclado (AJUSTE-042): o campo já abre com o foco, o
// teclado fica aberto, e o cartão aparece acima dele.
const React = require("react");
const {
  DeviceEventEmitter,
  Keyboard,
  Modal,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
} = require("react-native");
const { act, create } = require("react-test-renderer");
const AppModal = require("@/components/ui/AppModal").default;
const FolderFormModal = require("@/features/files/components/FolderFormModal").default;

let renderer;
let dismiss;

beforeEach(() => {
  dismiss = jest
    .spyOn(Keyboard, "dismiss")
    .mockImplementation(() => DeviceEventEmitter.emit("keyboardDidHide"));
});

afterEach(() => {
  act(() => renderer.unmount());
  jest.restoreAllMocks();
});

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

const field = () => renderer.root.findByType(TextInput);
const scroll = () => renderer.root.findByType(ScrollView);

/** O aviso do celular de que a janela terminou de abrir. */
const finishOpening = () => act(() => renderer.root.findByType(Modal).props.onShow?.({}));

it.each([
  ["Nova pasta", { mode: "create" }],
  ["Renomear pasta", { mode: "rename", initialName: "Contratos" }],
])("\"%s\" abre com o teclado, e ele não é fechado", (title, props) => {
  render(<FolderFormModal {...props} visible />);
  expect(renderer.root.findAllByType(Text).map((node) => node.props.children)).toContain(title);
  expect(field().props.autoFocus).toBe(true);

  finishOpening();

  expect(dismiss).not.toHaveBeenCalled();
});

it.each([
  ["só com texto", null],
  ["com conteúdo próprio", <Text key="conteudo">Escolha os responsáveis</Text>],
])("os outros avisos continuam fechando o teclado ao abrir (%s)", (_name, children) => {
  render(
    <AppModal title="Reativar setor?" visible>
      {children}
    </AppModal>,
  );
  finishOpening();

  expect(dismiss).toHaveBeenCalledTimes(1);
});

// O cartão tem 438 de altura, com margem de 24 da tela. O campo, de 53, começa a 233 do topo
// dele, e "Cancelar", o último botão, termina a 414.
const MARGIN = 24;
const CARD = { height: 438, field: 233, fieldHeight: 53, lastButton: 414 };

it.each([
  ["iPhone com botão", { window: 667, keyboardTop: 407, keyboard: 260 }],
  ["iPhone sem botão", { window: 852, keyboardTop: 516, keyboard: 336 }],
  ["Android baixo que não encolhe", { window: 640, keyboardTop: 380, keyboard: 260 }],
  ["Android baixo que encolhe", { window: 380, keyboardTop: 380, keyboard: 260 }],
])("%s: com o teclado aberto, o campo e os botões ficam acima dele", (_name, device) => {
  render(<FolderFormModal mode="create" visible />);
  const visibleHeight = device.window - 2 * MARGIN;
  let cardTop;
  scroll().instance.measureInWindow = (callback) => callback(0, MARGIN, 312, visibleHeight);
  scroll().instance.scrollTo = ({ y }) => {
    cardTop -= y;
  };
  field().instance.measureInWindow = (callback) =>
    callback(0, cardTop + CARD.field, 264, CARD.fieldHeight);

  // O campo pede o teclado ao aparecer, antes de a janela terminar de abrir.
  act(() => {
    field().props.onFocus({});
    DeviceEventEmitter.emit("keyboardDidShow", {
      endCoordinates: { screenY: device.keyboardTop, height: device.keyboard },
    });
  });
  finishOpening();

  // O espaço do teclado continua reservado: ele não fechou.
  const { paddingBottom } = StyleSheet.flatten(scroll().props.contentContainerStyle);
  expect(paddingBottom).toBe(device.keyboard);

  const contentHeight = Math.max(visibleHeight, CARD.height + paddingBottom);
  cardTop = MARGIN + (contentHeight - paddingBottom - CARD.height) / 2;
  act(() => scroll().props.onContentSizeChange(312, contentHeight));

  expect(cardTop + CARD.field).toBeGreaterThanOrEqual(MARGIN);
  expect(cardTop + CARD.lastButton).toBeLessThanOrEqual(device.keyboardTop);
});
