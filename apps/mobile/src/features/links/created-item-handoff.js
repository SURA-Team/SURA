// Item recém-cadastrado que volta para a seleção de Vínculos que abriu o
// cadastro (FR-018 da SPEC-008; DOC-071 q4). O Expo Router não devolve valor
// ao voltar, e navegar de novo para a seleção empilharia outra instância da
// tela, perdendo a seleção em andamento: o valor fica em memória, com vida
// curta, e nada é gravado no aparelho (D6 da pesquisa da SPEC-008).
//
// Fluxo: a seleção chama `startCreatedItemHandoff` antes de abrir o cadastro
// com `origin=links`; o cadastro, ao concluir, chama `offerCreatedItem`; a
// seleção, ao ganhar o foco, chama `takeCreatedItem`, que devolve o item uma
// única vez e limpa a espera. Cancelar o cadastro volta sem item.

export const CREATED_ITEM_KINDS = Object.freeze({
  SECTOR: "sector",
  JOB_TITLE: "jobTitle",
});

// Parâmetro de rota que o cadastro recebe quando é aberto por uma seleção.
export const LINKS_ORIGIN = "links";

let awaiting = null;
let item = null;

/** A seleção vai abrir o cadastro de `kind` e espera o item de volta. */
export function startCreatedItemHandoff(kind) {
  awaiting = kind;
  item = null;
}

/**
 * O cadastro de `kind` foi concluído. Ignorado quando nenhuma seleção espera
 * um item desse tipo. Devolve se o item foi aceito.
 */
export function offerCreatedItem(kind, created) {
  if (awaiting !== kind || !created?.id) return false;

  item = { id: created.id, name: created.name };
  return true;
}

/**
 * O item cadastrado para a seleção de `kind`, ou `null`. Devolve o item uma
 * única vez e encerra a espera, com ou sem item.
 */
export function takeCreatedItem(kind) {
  if (awaiting !== kind) return null;

  const taken = item;
  awaiting = null;
  item = null;
  return taken;
}

/** Volta ao estado inicial. Usado pelos testes. */
export function resetCreatedItemHandoff() {
  awaiting = null;
  item = null;
}
