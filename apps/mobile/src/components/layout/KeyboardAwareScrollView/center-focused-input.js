/**
 * Quanto o campo focado precisa deslocar para ficar centrado na área visível.
 *
 * Área visível é o trecho da rolagem que sobra acima do teclado — não a altura
 * da tela. Quando o teclado está fechado, é a rolagem inteira.
 *
 * Separada da renderização de propósito: é a única parte calculável do
 * comportamento, e é onde estão os limites que erram na prática (offset
 * negativo, fim da rolagem, campo que já está no lugar).
 *
 * @param {object} input medidas do campo em tela: `y` e `height`.
 * @param {object} scroll medidas da rolagem em tela: `y` e `height`.
 * @param {number|null} keyboardTop topo do teclado em tela, ou `null` se fechado.
 * @param {number} offset deslocamento atual da rolagem.
 * @param {number} maxOffset maior deslocamento possível, ou seja
 *   `contentHeight - scrollHeight`. Negativo quando o conteúdo cabe inteiro.
 * @param {number} [tolerance] abaixo disso, não vale mexer.
 * @returns {number|null} o novo deslocamento, ou `null` quando não há o que
 *   fazer.
 */
export default function centerFocusedInput({
  input,
  scroll,
  keyboardTop,
  offset,
  maxOffset,
  tolerance = 4,
}) {
  // Altura zero é campo que saiu da tela: a anotação do último campo focado
  // sobrevive ao fechamento do teclado, e até o próximo foco ela pode apontar
  // para algo que já foi desmontado. Medir isso devolve zeros.
  if (!input || input.height <= 0) return null;
  if (!scroll || scroll.height <= 0) return null;

  const visibleBottom =
    keyboardTop === null || keyboardTop === undefined
      ? scroll.y + scroll.height
      : Math.min(keyboardTop, scroll.y + scroll.height);
  const visibleHeight = visibleBottom - scroll.y;

  // Teclado cobrindo tudo: rolar não revela nada.
  if (visibleHeight <= 0) return null;

  const visibleCenter = scroll.y + visibleHeight / 2;
  const inputCenter = input.y + input.height / 2;
  const distanceToCenter = inputCenter - visibleCenter;

  if (Math.abs(distanceToCenter) < tolerance) return null;

  // Nunca rola além do que existe: acima do topo não há conteúdo, e passar do
  // fim deixaria um vazio embaixo. Quando o conteúdo cabe inteiro, `maxOffset` é
  // negativo e o teto vira zero.
  const upperBound = Math.max(0, maxOffset);
  const nextOffset = Math.min(
    Math.max(0, offset + distanceToCenter),
    upperBound,
  );

  // Bateu no limite e o resultado é o de agora: melhor posição possível.
  if (Math.abs(nextOffset - offset) < tolerance) return null;

  return nextOffset;
}
