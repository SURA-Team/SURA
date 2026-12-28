// Altura do campo de escrever (CHAT 24.01, 24.04 e 30.12): uma linha enquanto
// está vazio, mais uma a cada linha de texto e, a partir da sexta, a mesma
// altura, com o texto rolando dentro do campo.
//
// No celular, o campo já cresce com o texto, entre a altura mínima e a máxima.
// No navegador, o campo de várias linhas tem altura fixa: quem o ajusta é
// `fitWebField`.

/** Altura de uma linha do texto (Inter 16/23). */
export const COMPOSER_LINE_HEIGHT = 23;

/** Altura do campo com uma linha. */
export const COMPOSER_MIN_HEIGHT = 44;

/** Linhas à vista; as seguintes rolam dentro do campo. */
export const COMPOSER_MAX_LINES = 6;

// Borda e espaço interno, em cima e embaixo.
const FRAME_HEIGHT = COMPOSER_MIN_HEIGHT - COMPOSER_LINE_HEIGHT;

/**
 * Altura máxima do campo: 6 linhas, já com a letra do sistema (`fontScale`).
 * Com a letra muito grande e o teclado aberto, 6 linhas tomariam a tela: o
 * campo fica com no máximo metade do que está à vista (`visibleHeight`), sem
 * cortar uma linha ao meio.
 */
export function composerMaxHeight({ fontScale = 1, visibleHeight = Infinity } = {}) {
  const line = COMPOSER_LINE_HEIGHT * fontScale;
  const fitting = Math.floor((visibleHeight / 2 - FRAME_HEIGHT) / line);

  return FRAME_HEIGHT + line * Math.min(COMPOSER_MAX_LINES, Math.max(1, fitting));
}

/** Altura do campo para um texto que pede `contentHeight`, com a borda e o espaço interno. */
export function composerHeight(contentHeight, maxHeight = composerMaxHeight()) {
  return Math.min(Math.max(contentHeight, COMPOSER_MIN_HEIGHT), maxHeight);
}

/** Ajusta o campo do navegador ao texto. Sem o elemento da página, nada muda. */
export function fitWebField(node, maxHeight) {
  if (!node?.style) return;

  // O navegador não mede menos que a altura atual: sem zerar, o campo só cresceria.
  // A caixa em volta segura a altura durante a medida; sem isso, a lista de mensagens
  // cresce por um instante e, no navegador que não a corrige, sai do fim a cada letra.
  const box = node.parentElement;
  if (box) box.style.height = `${box.offsetHeight}px`;
  // Com a altura zerada, o navegador do computador mostra a barra de rolagem, que
  // estreita o texto e somaria uma linha: ela fica escondida durante a medida.
  node.style.overflowY = "hidden";
  node.style.height = "0px";
  const border = node.offsetHeight - node.clientHeight;
  node.style.height = `${composerHeight(node.scrollHeight + border, maxHeight)}px`;
  node.style.overflowY = "";
  if (box) box.style.height = "";
}
