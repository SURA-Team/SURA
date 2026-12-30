// Distância do fim em que a conversa e o tópico ainda o acompanham. Mais longe
// que isso, a pessoa lê mensagens antigas e não sai do lugar.
const STICK_TO_END_DISTANCE = 80;

/** Se as medidas mostram o fim da lista. Sem a altura dela, ainda não dá para saber. */
export function isNearListEnd({ offset, contentHeight, viewportHeight }) {
  return viewportHeight > 0 && contentHeight - (offset + viewportHeight) < STICK_TO_END_DISTANCE;
}

/**
 * Leva a lista ao fim. Quem sabe onde ele fica é o `ScrollView`: a `FlatList`
 * calcula pela média das linhas e, antes de medi-las, para no começo da lista
 * ou corta a mensagem nova (AJUSTE-039).
 *
 * O pedido se repete no quadro seguinte porque o Android cumpre os comandos
 * antes de montar a tela nova: o primeiro pode encontrar a lista no tamanho
 * antigo e parar antes do fim.
 */
export function showListEnd(listRef) {
  const scroll = () => listRef.current?.getScrollResponder()?.scrollToEnd({ animated: false });

  scroll();
  requestAnimationFrame(scroll);
}
