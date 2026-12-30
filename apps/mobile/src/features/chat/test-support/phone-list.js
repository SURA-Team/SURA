// Apoio dos testes de rolagem do Chat (AJUSTE-039): um celular de mentira, que calcula onde a
// conversa e o tópico param. Contar os pedidos de rolagem não bastava: a conta fechava com a lista
// parada no lugar errado, porque cada sistema cumpre o pedido numa hora.
// Só os testes usam; fica fora de `__tests__` para o Jest não o tratar como teste.
//
// O que ele imita, lido no código nativo do React Native 0.88:
// - os avisos chegam nesta ordem: a altura da lista, a do conteúdo e, por último, a das linhas. Os
//   dois primeiros só saem quando a altura muda;
// - o Android cumpre o pedido antes de montar a tela nova, e o iPhone, depois;
// - com `maintainVisibleContentPosition`, a lista vai atrás da primeira linha à vista, a contar da
//   `minIndexForVisible` da tela antiga. Se essa linha sai, a lista fica onde estava. O Android não
//   a deixa passar das pontas; o iPhone deixa, até o pedido seguinte;
// - o Android tira da tela as linhas que não aparecem, e só conta as outras, a menos que a lista tenha
//   `removeClippedSubviews={false}`;
// - a rolagem que não sai do lugar não é avisada. A que sai pode ser avisada só depois de a tela
//   mudar.
/* global jest */
import { FlatList, StyleSheet } from "react-native";
import { act } from "react-test-renderer";

// O `ItemSeparatorComponent` da conversa e o `gap` do tópico.
const ROW_GAP = 10;
// O estado sem linhas, como o "Carregando".
const EMPTY_HEIGHT = 300;
// A tela tenta de novo mostrar a linha que ainda não foi medida.
const RETRY_DELAY_MS = 60;

const blankScreen = (list = null) => ({
  list,
  offset: 0,
  height: 0,
  content: 0,
  tops: new Map(),
  // O que o app já sabe: vem dos avisos, e pode estar atrás do que o celular mostra.
  told: { height: null, content: null, tops: new Map(), lastIndex: -1 },
});

/**
 * @param {{ getList: () => object, heightOf: (row: object) => number, system: "android" | "ios", height: number }} options
 *   `getList` acha a `FlatList` na tela, e `height` é a altura dela, que muda com `resize`.
 */
export function createPhone({ getList, heightOf, system, height }) {
  let screen = blankScreen();
  let requests = [];
  let frames = [];

  jest.spyOn(global, "requestAnimationFrame").mockImplementation((callback) => frames.push(callback));
  jest.spyOn(FlatList.prototype, "getScrollResponder").mockImplementation(() => ({
    scrollToEnd: () => requests.push(() => moveTo(Infinity)),
  }));
  jest.spyOn(FlatList.prototype, "scrollToOffset").mockImplementation(({ offset }) => {
    requests.push(() => moveTo(offset));
  });
  jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(function scrollToIndex({ index }) {
    const row = this.props.data[index];
    if (!row) throw new Error(`scrollToIndex out of range: ${index}`);
    if (index > screen.told.lastIndex) {
      this.props.onScrollToIndexFailed({ index, averageItemLength: 0 });
      return;
    }
    const top = screen.told.tops.get(row.key) ?? 0;
    requests.push(() => moveTo(top));
  });

  const clamp = (offset) => Math.min(Math.max(0, offset), Math.max(0, screen.content - screen.height));
  const moveTo = (offset) => place(clamp(offset));

  function place(offset) {
    if (Math.abs(offset - screen.offset) < 0.5) return;

    screen.offset = offset;
    tellScroll();
  }

  function tellScroll() {
    getList().props.onScroll({
      nativeEvent: {
        contentOffset: { x: 0, y: screen.offset },
        contentSize: { width: 390, height: screen.content },
        layoutMeasurement: { width: 390, height: screen.height },
      },
    });
  }

  function fulfill() {
    while (requests.length) requests.shift()();
  }

  /** As alturas do que o React desenhou, com as linhas embaixo quando a lista pede. */
  function measure(props) {
    const { contentContainerStyle, data, ListHeaderComponent, maintainVisibleContentPosition } = props;
    const { flexGrow, justifyContent, padding = 0, paddingTop = padding, paddingBottom = padding } =
      StyleSheet.flatten(contentContainerStyle);
    const rows = [...(ListHeaderComponent ? [{ key: "header", kind: "header" }] : []), ...data];
    const tops = new Map();
    let bottom = paddingTop;
    for (const row of rows) {
      tops.set(row.key, bottom);
      bottom += heightOf(row) + ROW_GAP;
    }
    const natural = data.length ? bottom - ROW_GAP + paddingBottom : EMPTY_HEIGHT;
    const content = flexGrow ? Math.max(height, natural) : natural;
    if (justifyContent === "flex-end") tops.forEach((top, key) => tops.set(key, top + content - natural));
    // A `FlatList` não conta o cabeçalho.
    const firstAnchor = maintainVisibleContentPosition
      ? maintainVisibleContentPosition.minIndexForVisible + (ListHeaderComponent ? 1 : 0)
      : Infinity;

    const clips = system === "android" && props.removeClippedSubviews !== false;

    return { height, content, tops, firstAnchor, clips, lastIndex: data.length - 1 };
  }

  /** A linha que segura o lugar da leitura. */
  function heldKey() {
    const keys = [...screen.tops.keys()];
    const bottomOf = (key) => screen.tops.get(keys[keys.indexOf(key) + 1]) ?? Infinity;
    const isOnScreen = (key) =>
      bottomOf(key) > screen.offset && screen.tops.get(key) < screen.offset + screen.height;

    return (screen.clips ? keys.filter(isOnScreen) : keys)
      .slice(screen.firstAnchor)
      .find((key) => bottomOf(key) > screen.offset);
  }

  /** Põe a tela nova no lugar da antiga, atrás da primeira linha que estava à vista. */
  function mount({ height: nextHeight, content, tops, firstAnchor, clips }) {
    const held = heldKey();
    const shift = tops.has(held) ? tops.get(held) - screen.tops.get(held) : 0;
    Object.assign(screen, { height: nextHeight, content, tops, firstAnchor, clips });
    place(system === "ios" ? screen.offset + shift : clamp(screen.offset + shift));
  }

  /** O celular mostra o que mudou na tela e cumpre os pedidos, até ela parar. */
  async function settle() {
    const { instance, props } = getList();
    if (instance !== screen.list) screen = blankScreen(instance);
    const next = measure(props);

    await act(async () => {
      const { told } = screen;
      if (told.height !== next.height) {
        props.onLayout({ nativeEvent: { layout: { x: 0, y: 0, width: 390, height: next.height } } });
      }
      if (told.content !== next.content) props.onContentSizeChange(390, next.content);
      screen.told = { ...next, lastIndex: Math.max(told.lastIndex, next.lastIndex) };

      if (system === "android") fulfill();
      mount(next);
      fulfill();
      for (const draw of frames.splice(0)) draw();
      fulfill();
      await new Promise((resolve) => setTimeout(resolve, RETRY_DELAY_MS));
      fulfill();
    });
    if (getList().instance !== screen.list || measure(getList().props).content !== screen.content) await settle();
  }

  return {
    settle,
    /** O teclado, ou o campo de escrever, muda a altura da lista. */
    async resize(nextHeight) {
      height = nextHeight;
      await settle();
    },
    /** A pessoa rola a lista. */
    async drag(offset) {
      await act(async () => {
        getList().props.onScrollBeginDrag?.();
        moveTo(offset);
      });
      await settle();
    },
    /** O aviso da última rolagem chega atrasado: a tela já mudou, e as medidas ainda são as de antes. */
    lateScroll: () => act(async () => tellScroll()),
    /** Quanto falta para o fim aparecer; negativo quando sobra vazio embaixo dele. */
    distanceToEnd: () => screen.content - (screen.offset + screen.height),
    /** A que altura da tela a linha aparece. */
    topOf: (key) => screen.tops.get(key) - screen.offset,
  };
}
