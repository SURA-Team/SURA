// Altura do menu da mensagem (AJUSTE-007; CHAT 30.01), separada do gesto para os
// testes a chamarem direto. As duas últimas funções são worklets: rodam na thread
// de UI enquanto a pessoa puxa a barrinha.

// No frame, a folha tem 333 dos 844 pontos da tela, com 32 de margem embaixo.
const FRAME_RATIO = 333 / 844;
export const MENU_BOTTOM_PADDING = 32;

/** Folga entre a barra do celular, no topo, e o menu todo aberto. */
export const MENU_TOP_GAP = 8;

// Quanto a barrinha precisa andar para mudar a altura, e quanto do embalo do dedo
// conta ao soltar, em segundos.
const PULL_THRESHOLD = 24;
const FLING_PROJECTION = 0.12;

/**
 * As duas alturas em que o menu para: `initial`, a do frame, e `full`, a de tudo à
 * mostra ou a do topo da tela. Com poucas opções, as duas são o tamanho delas.
 *
 * @param {{ screenHeight: number, topInset?: number, bottomInset?: number,
 *   contentHeight?: number }} sizes `contentHeight` é a altura do menu inteiro, sem
 *   rolagem; antes da medida, fica de fora.
 * @returns {{ initial: number, full: number }}
 */
export function menuHeightBounds({ screenHeight, topInset = 0, bottomInset = 0, contentHeight = Infinity }) {
  const content = Math.ceil(contentHeight);
  const full = Math.min(Math.max(screenHeight - topInset - MENU_TOP_GAP, 0), content);
  // A barra de baixo do celular, quando passa da margem do frame, soma na altura:
  // o que se vê acima dela continua do tamanho do frame.
  const frame = Math.round(screenHeight * FRAME_RATIO) + Math.max(bottomInset - MENU_BOTTOM_PADDING, 0);

  return { initial: Math.min(frame, full), full };
}

/** Altura enquanto a barrinha é puxada: segue o dedo, sem passar das duas alturas. */
export function pulledMenuHeight(startHeight, translationY, bounds) {
  "worklet";

  return Math.min(Math.max(startHeight - translationY, bounds.initial), bounds.full);
}

/**
 * Altura final ao soltar a barrinha: puxar para cima abre até `full`, e para baixo
 * volta à `initial`. Um movimento pequeno, sem embalo, não muda nada.
 */
export function settledMenuHeight(startHeight, translationY, velocityY, bounds) {
  "worklet";

  const moved = translationY + velocityY * FLING_PROJECTION;
  if (moved <= -PULL_THRESHOLD) return bounds.full;
  if (moved >= PULL_THRESHOLD) return bounds.initial;

  return bounds.full - startHeight < startHeight - bounds.initial ? bounds.full : bounds.initial;
}
