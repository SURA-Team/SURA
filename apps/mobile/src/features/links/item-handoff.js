// Passagem do item recém-cadastrado entre as telas de Vínculos (SPEC-008, D6
// revista em 2026-12-09). O Expo Router não devolve valor ao voltar, e navegar
// de novo para a tela de origem empilharia outra instância dela, perdendo o que
// estava em andamento: o valor fica em memória, com vida curta, e nada é
// gravado no aparelho.
//
// A seleção (setores do tipo ou cargos do setor) abre a espera antes de abrir o
// cadastro com `origin=links`; o cadastro, ao concluir, oferece o item
// recém-cadastrado; a seleção chama `takeItemHandoff` ao ganhar o foco: o valor
// vem uma única vez e a espera acaba. Voltar sem oferta (cancelar) não entrega
// nada.

export const HANDOFF_KINDS = Object.freeze({
  CREATED_SECTOR: "createdSector",
  CREATED_JOB_TITLE: "createdJobTitle",
});

// Parâmetro de rota que o cadastro recebe quando é aberto por uma seleção.
export const LINKS_ORIGIN = "links";

// Uma espera por tipo: `{ value }`.
const waits = new Map();

/** Abre a espera de `kind`. */
export function startItemHandoff(kind) {
  waits.set(kind, { value: null });
}

/**
 * Oferece o valor a quem espera `kind`. Ignorado sem espera desse tipo ou sem
 * valor. Devolve se o valor foi aceito.
 */
export function offerItemHandoff(kind, value) {
  const wait = waits.get(kind);
  if (!wait || value == null) return false;

  wait.value = value;
  return true;
}

/**
 * O valor oferecido a `kind`, ou `null`. Devolve o valor uma única vez e
 * encerra a espera, com ou sem valor.
 */
export function takeItemHandoff(kind) {
  const wait = waits.get(kind);
  if (!wait) return null;

  waits.delete(kind);
  return wait.value;
}

/** Item `{ id, name }` só com os campos que a passagem leva. */
export function handoffItem(item) {
  return item?.id ? { id: item.id, name: item.name } : null;
}

/** Volta ao estado inicial. Usado pelos testes. */
export function resetItemHandoff() {
  waits.clear();
}
