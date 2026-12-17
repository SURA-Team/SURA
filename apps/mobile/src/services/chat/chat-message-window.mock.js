// Janela de `listConversationMessages` no mock de cliente (SPEC-026, T013),
// pela semântica da pesquisa R2 da spec (`specs/026-historico-de-mensagens/
// research.md`) e pela descrição da operação no Contrato OpenAPI de Chat:
//
// - no máximo um modo entre `afterSeq`, `beforeSeq` e `aroundSeq`; dois ou
//   mais são HTTP 400 `VALIDATION_ERROR`, com `details.field` igual ao segundo
//   nessa ordem;
// - sem modo, as `limit` mais recentes; `afterSeq` e `beforeSeq` exclusivos;
//   `aroundSeq` inclusivo, com até `floor(limit / 2)` antes e o resto a partir
//   dele, sem completar um lado com o outro;
// - itens sempre em ordem crescente de `seq`; um `seq` que a pessoa não vê vale
//   como posição, sem erro;
// - `hasMoreBefore` e `hasMoreAfter` em todos os modos, e `hasMore` com o
//   significado da SPEC-024.
//
// Só o mock usa este arquivo: no aplicativo real, a regra vale no servidor.

export const MESSAGE_WINDOW_MODE = Object.freeze({
  LATEST: "latest",
  AFTER: "after",
  BEFORE: "before",
  AROUND: "around",
});

// Ordem dos parâmetros para escolher o `details.field` da recusa, e o mínimo
// de cada um no contrato.
const MODE_PARAMS = Object.freeze([
  { field: "afterSeq", mode: MESSAGE_WINDOW_MODE.AFTER, minimum: 0 },
  { field: "beforeSeq", mode: MESSAGE_WINDOW_MODE.BEFORE, minimum: 1 },
  { field: "aroundSeq", mode: MESSAGE_WINDOW_MODE.AROUND, minimum: 1 },
]);

const isAbsent = (value) => value === undefined || value === null;

/**
 * Lê o modo pedido. Devolve `{ mode, point }` ou `{ invalidField }`: o segundo
 * modo informado, ou o primeiro valor fora do contrato (inteiro abaixo do
 * mínimo ou que não é inteiro).
 */
export function readMessageWindowMode(params = {}) {
  const given = MODE_PARAMS.filter(({ field }) => !isAbsent(params[field]));

  if (given.length > 1) return { invalidField: given[1].field };
  if (given.length === 0) return { mode: MESSAGE_WINDOW_MODE.LATEST, point: null };

  const [{ field, mode, minimum }] = given;
  const point = Number(params[field]);
  if (!Number.isInteger(point) || point < minimum) return { invalidField: field };

  return { mode, point };
}

/**
 * A janela sobre `visible`, as mensagens que a pessoa vê, em ordem crescente
 * de `seq`. Devolve `{ items, hasMore, hasMoreBefore, hasMoreAfter }`.
 *
 * Com `items` vazio, `hasMoreBefore` e `hasMoreAfter` dizem se há mensagem
 * visível de cada lado da fronteira do modo: `afterSeq` separa `seq <= ponto`
 * de `seq > ponto`; `beforeSeq` e `aroundSeq` separam `seq < ponto` de
 * `seq >= ponto`.
 */
export function messageWindowOf(visible, { mode, point, limit }) {
  let items;
  let isBefore;

  switch (mode) {
    case MESSAGE_WINDOW_MODE.AFTER:
      items = visible.filter((item) => item.seq > point).slice(0, limit);
      isBefore = (seq) => seq <= point;
      break;
    case MESSAGE_WINDOW_MODE.BEFORE:
      items = visible.filter((item) => item.seq < point).slice(-limit);
      isBefore = (seq) => seq < point;
      break;
    case MESSAGE_WINDOW_MODE.AROUND: {
      const beforeCount = Math.floor(limit / 2);
      const earlier = beforeCount > 0
        ? visible.filter((item) => item.seq < point).slice(-beforeCount)
        : [];
      const later = visible.filter((item) => item.seq >= point).slice(0, limit - beforeCount);
      items = [...earlier, ...later];
      isBefore = (seq) => seq < point;
      break;
    }
    default:
      items = visible.slice(-limit);
      isBefore = () => true;
  }

  let hasMoreBefore;
  let hasMoreAfter;

  if (items.length > 0) {
    const first = items[0].seq;
    const last = items[items.length - 1].seq;
    hasMoreBefore = visible.some((item) => item.seq < first);
    hasMoreAfter = visible.some((item) => item.seq > last);
  } else {
    hasMoreBefore = visible.some((item) => isBefore(item.seq));
    hasMoreAfter = visible.some((item) => !isBefore(item.seq));
  }

  let hasMore;
  if (mode === MESSAGE_WINDOW_MODE.AFTER) hasMore = hasMoreAfter;
  else if (mode === MESSAGE_WINDOW_MODE.AROUND) hasMore = hasMoreBefore || hasMoreAfter;
  else hasMore = hasMoreBefore;

  return { items, hasMore, hasMoreBefore, hasMoreAfter };
}
