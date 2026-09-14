// Regras do arrasto de um colaborador vinculado, no estilo do Gmail: para a
// esquerda inativa, para a direita move.
//
// As funções são worklets porque rodam na thread de UI, dentro do gesto, a cada
// quadro. Continuam sendo JavaScript comum, então os testes as chamam direto.

export const SWIPE_ACTION = Object.freeze({
  INACTIVATE: "inactivate",
  MOVE: "move",
});

// Fração da largura do card que precisa ser arrastada para a ação valer. Com
// um mínimo em pontos: em telas estreitas 30% seria pouco e dispararia sem
// querer numa rolagem torta.
export const SWIPE_THRESHOLD_RATIO = 0.3;
export const SWIPE_MIN_DISTANCE = 72;

// Um arrasto rápido vale mesmo sem chegar ao limite, desde que tenha andado ao
// menos metade dele — é como se faz no Gmail, sem precisar atravessar a tela.
export const SWIPE_FLING_VELOCITY = 800;

/** Distância, em pontos, a partir da qual soltar o card dispara a ação. */
export function swipeThresholdFor(width) {
  "worklet";

  return Math.max(SWIPE_MIN_DISTANCE, (width || 0) * SWIPE_THRESHOLD_RATIO);
}

/**
 * O quanto o arrasto já andou em direção ao limite, de 0 a 1. É o que acende a
 * cor da ação no fundo: até 1 ela vai aparecendo, em 1 soltar já dispara.
 */
export function swipeProgress(translationX, width) {
  "worklet";

  return Math.min(1, Math.abs(translationX) / swipeThresholdFor(width));
}

/**
 * Qual ação o arrasto dispara ao soltar, ou `null` para o card voltar.
 *
 * Esquerda (deslocamento negativo) inativa; direita move. Um arrasto rápido na
 * direção contrária à que o card andou não conta: é o usuário desistindo.
 */
export function resolveSwipeAction(translationX, velocityX, width) {
  "worklet";

  if (!translationX) return null;

  const threshold = swipeThresholdFor(width);
  const distance = Math.abs(translationX);
  const isSameDirection = Math.sign(velocityX) === Math.sign(translationX);
  const isFling =
    isSameDirection &&
    Math.abs(velocityX) >= SWIPE_FLING_VELOCITY &&
    distance >= threshold / 2;

  if (distance < threshold && !isFling) return null;

  // Passou do limite mas voltando rápido: desistência.
  if (
    distance >= threshold &&
    !isSameDirection &&
    Math.abs(velocityX) >= SWIPE_FLING_VELOCITY
  ) {
    return null;
  }

  return translationX < 0 ? SWIPE_ACTION.INACTIVATE : SWIPE_ACTION.MOVE;
}
