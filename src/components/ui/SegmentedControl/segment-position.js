// Regras do arrasto do SegmentedControl. A posição é medida em opções (0 é a
// primeira, 0,5 o meio do caminho). Worklets: rodam na thread de UI durante o
// gesto, e os testes as chamam direto.

// Quanto do embalo do dedo conta ao soltar, em segundos.
export const SEGMENT_FLING_PROJECTION = 0.12;

export function clampSegmentPosition(position, count) {
  "worklet";

  return Math.min(Math.max(position, 0), Math.max(count - 1, 0));
}

/** Posição durante o arrasto: a inicial mais o deslocamento do dedo. */
export function dragSegmentPosition(startPosition, translationX, segmentWidth, count) {
  "worklet";

  if (!segmentWidth) return clampSegmentPosition(startPosition, count);

  return clampSegmentPosition(startPosition + translationX / segmentWidth, count);
}

/** Opção em que o marcador para ao soltar, considerando o embalo. */
export function resolveSegmentIndex(position, velocityX, segmentWidth, count) {
  "worklet";

  const momentum = segmentWidth
    ? (velocityX * SEGMENT_FLING_PROJECTION) / segmentWidth
    : 0;

  return Math.round(clampSegmentPosition(position + momentum, count));
}

/** Opção sob um toque em `x`. */
export function segmentIndexAt(x, segmentWidth, count) {
  "worklet";

  if (!segmentWidth) return 0;

  return clampSegmentPosition(Math.floor(x / segmentWidth), count);
}
