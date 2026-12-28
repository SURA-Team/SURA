// Opções de propriedade, setor e cargo do painel "Filtrar usuários", vindas de
// `getUserFilterOptions` (SPEC-019, história 3): com uma propriedade escolhida,
// o setor oferece só os setores dela; com um setor, o cargo oferece só os
// cargos dele (USR 19.02).

const collator = new Intl.Collator("pt-BR");
const byName = (a, b) => collator.compare(a.name, b.name);
const toRef = ({ id, name }) => ({ id, name });

function unique(items) {
  return [...new Map(items.map((item) => [item.id, toRef(item)])).values()].sort(byName);
}

/** Dicas do USR 19.02. */
export const FILTER_OPTION_HINTS = Object.freeze({
  properties: "Só propriedades ativas que você pode ver.",
  sectors: (propertyName) => `Setores do ${propertyName}.`,
  jobTitles: (sectorName) => `Cargos da ${sectorName}.`,
});

/**
 * Opções e dicas de cada campo para o rascunho do painel. Sem `tree`, valem as
 * listas planas, sem restrição.
 *
 * @param {{ properties, sectors, jobTitles, tree? }} options `toFilterOptions`.
 * @param {{ propertyId?: string, sectorId?: string }} draft
 */
export function narrowFilterOptions(options, draft) {
  const hints = { properties: FILTER_OPTION_HINTS.properties };
  if (!options.tree) return { ...options, hints };

  const property = options.tree.find((item) => item.id === draft.propertyId);
  const sectorPool = property ? property.sectors : options.tree.flatMap((item) => item.sectors);
  const chosenSectors = sectorPool.filter((sector) => sector.id === draft.sectorId);
  const jobTitlePool = draft.sectorId ? chosenSectors : sectorPool;

  if (property) hints.sectors = FILTER_OPTION_HINTS.sectors(property.name);
  if (chosenSectors.length > 0) {
    hints.jobTitles = FILTER_OPTION_HINTS.jobTitles(chosenSectors[0].name);
  }

  return {
    properties: options.properties,
    sectors: unique(sectorPool),
    jobTitles: unique(jobTitlePool.flatMap((sector) => sector.jobTitles)),
    hints,
  };
}

/**
 * O rascunho depois de mudar um campo: setor e cargo que deixam de estar entre
 * as opções voltam a "Todos".
 */
export function changeFilterOption(options, draft, key, value) {
  let next = { ...draft, [key]: value };
  if (!options?.tree) return next;

  if (
    next.sectorId &&
    !narrowFilterOptions(options, next).sectors.some((item) => item.id === next.sectorId)
  ) {
    next = { ...next, sectorId: "", jobTitleId: "" };
  }
  if (
    next.jobTitleId &&
    !narrowFilterOptions(options, next).jobTitles.some((item) => item.id === next.jobTitleId)
  ) {
    next = { ...next, jobTitleId: "" };
  }

  return next;
}
