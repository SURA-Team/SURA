// Textos dos números de cargos (SPEC-011). `null` é "indisponível" e campo
// ausente é "fora do alcance de quem consulta" (D3): o app não soma nem decide
// alcance, só mostra o que o servidor devolve.

export const UNAVAILABLE_VALUE = "—";

/** 1284 → "1.284". */
export function formatCount(count) {
  return String(count).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}

/** Número de uma caixa; `null` vira "—", nunca zero (FR-004). */
export function formatCountValue(count) {
  return count === null ? UNAVAILABLE_VALUE : formatCount(count);
}

/** Linha do cargo na lista (CARG 11.01 e 11.02); sem o campo, não há linha. */
export function formatLinkedCount(count) {
  if (count === undefined) return null;
  if (count === null) return "Vinculados: indisponível";
  if (count === 0) return "Nenhum vinculado";
  return `${formatCount(count)} ${count === 1 ? "vinculado" : "vinculados"}`;
}
