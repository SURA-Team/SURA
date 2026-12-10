// Passagem de itens entre as telas de Vínculos (SPEC-008, D6 revista pela
// DEC-045). O Expo Router não devolve valor ao voltar, e navegar de novo para
// a tela de origem empilharia outra instância dela, perdendo o que estava em
// andamento: o valor fica em memória, com vida curta, e nada é gravado no
// aparelho.
//
// Há duas passagens encadeadas, cada uma com a própria espera:
// - lista completa → seleção (`sectorsToAdd`, `jobTitlesToAdd`): a seleção
//   abre a espera com o contexto (`lockedIds` e, nos cargos, o nome do setor)
//   antes de abrir a lista completa; a lista lê o contexto, e "Adicionar N"
//   oferece os itens escolhidos;
// - cadastro → lista completa (`createdSector`, `createdJobTitle`): a lista
//   completa abre a espera antes de abrir o cadastro com `origin=links`; o
//   cadastro, ao concluir, oferece o item recém-cadastrado.
//
// Quem espera chama `takeItemHandoff` ao ganhar o foco: o valor vem uma única
// vez e a espera acaba. Voltar sem oferta (cancelar) não entrega nada.

export const HANDOFF_KINDS = Object.freeze({
  SECTORS_TO_ADD: "sectorsToAdd",
  JOB_TITLES_TO_ADD: "jobTitlesToAdd",
  CREATED_SECTOR: "createdSector",
  CREATED_JOB_TITLE: "createdJobTitle",
});

// Parâmetro de rota que o cadastro recebe quando é aberto pela lista completa.
export const LINKS_ORIGIN = "links";

// Uma espera por tipo: `{ context, value }`.
const waits = new Map();

/** Abre a espera de `kind`, com o contexto que a tela de destino vai ler. */
export function startItemHandoff(kind, context = null) {
  waits.set(kind, { context, value: null });
}

/** O contexto da espera de `kind`, ou `null` sem espera aberta. */
export function getItemHandoffContext(kind) {
  return waits.get(kind)?.context ?? null;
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
