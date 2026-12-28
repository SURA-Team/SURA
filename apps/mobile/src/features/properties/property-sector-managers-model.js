// Rascunho da lista de responsáveis do setor na propriedade (SPEC-009, T043;
// pesquisa D9), para a resposta rápida da edição (PROP 05.1, FR-010). O
// aplicativo só monta a lista e avisa antes de salvar; o servidor confere tudo
// (constituição, princípio VIII). Cada função devolve uma lista nova.
//
// Item do rascunho: `{ userId, name, jobTitleName, primary }`. Só `userId` e
// `primary` vão ao servidor.

/** De 0 a 5 responsáveis por setor em cada propriedade (DOC-068, q7). */
export const PROPERTY_SECTOR_MANAGERS_LIMIT = 5;

/** Motivos que impedem salvar o rascunho. */
export const SECTOR_MANAGERS_PROBLEMS = Object.freeze({
  LIMIT: "limit",
  PRIMARY_REQUIRED: "primaryRequired",
});

/**
 * Rascunho a partir da lista do contrato (`PropertySectorManager`: `id`,
 * `name` opcional e `primary`). O cargo não vem na lista; a tela o preenche
 * quando a pessoa é escolhida na busca.
 */
export function toSectorManagersDraft(managers) {
  return (managers ?? []).map(({ id, name, primary }) => ({
    userId: id,
    name: name ?? null,
    jobTitleName: null,
    primary: Boolean(primary),
  }));
}

/** Se ainda cabe outro responsável. */
export function canAddSectorManager(draft) {
  return (draft ?? []).length < PROPERTY_SECTOR_MANAGERS_LIMIT;
}

/**
 * Acrescenta a pessoa escolhida na busca (`LinkedUser` de
 * `listPropertyLinkedUsers`). A primeira é o principal (RN-ORG-44); as
 * seguintes entram como adicionais. Quem já está não se repete, e com 5 nada
 * muda.
 */
export function addSectorManager(draft, person) {
  const current = draft ?? [];

  if (!person?.id || !canAddSectorManager(current)) return current;
  if (current.some((manager) => manager.userId === person.id)) return current;

  return [
    ...current,
    {
      userId: person.id,
      name: person.name ?? null,
      jobTitleName: person.jobTitle?.name ?? null,
      primary: current.length === 0,
    },
  ];
}

/**
 * "Tornar principal": o anterior continua como adicional, na mesma edição
 * (RN-ORG-45).
 */
export function setPrimarySectorManager(draft, userId) {
  return (draft ?? []).map((manager) => ({ ...manager, primary: manager.userId === userId }));
}

/**
 * Retira o responsável. Quem sobra sozinho é o principal (RN-ORG-44); sem o
 * principal e com outros restantes, ninguém é promovido: quem edita escolhe
 * (RN-ORG-47).
 */
export function removeSectorManager(draft, userId) {
  const remaining = (draft ?? []).filter((manager) => manager.userId !== userId);

  return remaining.length === 1 ? [{ ...remaining[0], primary: true }] : remaining;
}

/**
 * O que impede salvar, ou `null`: mais de 5 (DOC-068, q7) ou, com dois ou mais,
 * nenhum ou mais de um principal (RN-ORG-43 e RN-ORG-47). Vazia ou com um
 * único item, a lista é válida.
 */
export function findSectorManagersProblem(draft) {
  const current = draft ?? [];

  if (current.length > PROPERTY_SECTOR_MANAGERS_LIMIT) return SECTOR_MANAGERS_PROBLEMS.LIMIT;
  if (current.length >= 2 && current.filter((manager) => manager.primary).length !== 1) {
    return SECTOR_MANAGERS_PROBLEMS.PRIMARY_REQUIRED;
  }

  return null;
}

/**
 * `PropertySectorManagersInput` do contrato: `[{ userId, primary }]`. Um único
 * item vai como principal, como o servidor o grava (RN-ORG-44).
 */
export function toSectorManagersInput(draft) {
  const current = draft ?? [];

  return current.map(({ userId, primary }) => ({
    userId,
    primary: current.length === 1 ? true : Boolean(primary),
  }));
}

function draftKey(draft) {
  return (draft ?? [])
    .map(({ userId, primary }) => `${userId}:${primary ? 1 : 0}`)
    .sort()
    .join("|");
}

/**
 * Se o rascunho mudou em relação à lista salva, para a guarda de saída. Como no
 * servidor, a mesma lista com o mesmo principal, em outra ordem, não é mudança.
 */
export function hasSectorManagersChanges(draft, saved) {
  return draftKey(draft) !== draftKey(saved);
}
