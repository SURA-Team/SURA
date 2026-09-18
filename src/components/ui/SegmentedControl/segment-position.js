// Regras do arrasto do seletor segmentado: onde o marcador branco está e em
// qual opção ele para ao soltar.
//
// A posição é medida em opções, não em pontos: 0 é a primeira, 1 a segunda, e
// 0,5 o marcador no meio do caminho. Assim a mesma conta vale para qualquer
// largura de tela e qualquer número de opções.
//
// São worklets porque rodam na thread de UI, a cada quadro do gesto. Continuam
// sendo JavaScript comum, então os testes as chamam direto.

// Quanto do embalo do dedo conta ao soltar, em segundos: um peteleco curto na
// direção de uma opção basta para ela ser escolhida.
export const SEGMENT_FLING_PROJECTION = 0.12;

/** Mantém a posição entre a primeira e a última opção. */
export function clampSegmentPosition(position, count) {
  "worklet";

  return Math.min(Math.max(position, 0), Math.max(count - 1, 0));
}

/**
 * Posição do marcador durante o arrasto: onde ele estava ao começar, mais o
 * quanto o dedo andou, convertido em opções.
 */
export function dragSegmentPosition(startPosition, translationX, segmentWidth, count) {
  "worklet";

  if (!segmentWidth) return clampSegmentPosition(startPosition, count);

  return clampSegmentPosition(startPosition + translationX / segmentWidth, count);
}

/**
 * Opção em que o marcador para ao soltar: a mais próxima de onde ele estaria
 * com o embalo do dedo somado.
 */
export function resolveSegmentIndex(position, velocityX, segmentWidth, count) {
  "worklet";

  const momentum = segmentWidth
    ? (velocityX * SEGMENT_FLING_PROJECTION) / segmentWidth
    : 0;

  return Math.round(clampSegmentPosition(position + momentum, count));
}

/** Opção sob um toque, a partir do `x` medido dentro da faixa das opções. */
export function segmentIndexAt(x, segmentWidth, count) {
  "worklet";

  if (!segmentWidth) return 0;

  return clampSegmentPosition(Math.floor(x / segmentWidth), count);
}
