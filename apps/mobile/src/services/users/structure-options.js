// Adaptador das opções de propriedade, setor e cargo (SPEC-019, research D10).
//
// Converte `StructureOptions` e `TransferOptions` do contrato de Usuários
// (`getUserFilterOptions`, `getInvitationOptions` e `getUserTransferOptions`) no
// formato que as telas já usam. A API e o mock passam pelo mesmo adaptador, para
// as telas receberem sempre o mesmo formato (ADR-021).

const collator = new Intl.Collator("pt-BR");
const byName = (a, b) => collator.compare(a.name, b.name);

const toRef = ({ id, name }) => ({ id, name });

/** `fixed` vira `scope`, só com os campos não nulos. */
function toScope(fixed) {
  const scope = {};
  if (fixed?.propertyId) scope.propertyId = fixed.propertyId;
  if (fixed?.sectorId) scope.sectorId = fixed.sectorId;

  return scope;
}

/** A árvore do contrato, copiada: propriedade → setores → cargos. */
function toTree(properties = []) {
  return properties.map((property) => ({
    id: property.id,
    name: property.name,
    sectors: (property.sectors ?? []).map((sector) => ({
      id: sector.id,
      name: sector.name,
      jobTitles: (sector.jobTitles ?? []).map(toRef),
    })),
  }));
}

/** `StructureOptions` do convite: `{ scope, properties }`. */
export function toInvitationOptions(options = {}) {
  return { scope: toScope(options.fixed), properties: toTree(options.properties) };
}

/**
 * `TransferOptions` da transferência: `{ scope, properties, current }`, com
 * `current` vindo de `currentLink` (`null` para quem não tem vínculo).
 */
export function toTransferOptions(options = {}) {
  const link = options.currentLink;

  return {
    ...toInvitationOptions(options),
    current: link
      ? {
          property: toRef(link.property),
          sector: toRef(link.sector),
          jobTitle: toRef(link.jobTitle),
        }
      : null,
  };
}

/**
 * `StructureOptions` do filtro da lista: as listas planas de propriedades,
 * setores e cargos, sem repetição e em ordem alfabética, e a árvore `tree`
 * (`toTree`), com que o painel restringe setor e cargo ao que está acima
 * deles (USR 19.02).
 */
export function toFilterOptions(options = {}) {
  const properties = new Map();
  const sectors = new Map();
  const jobTitles = new Map();

  for (const property of options.properties ?? []) {
    properties.set(property.id, toRef(property));
    for (const sector of property.sectors ?? []) {
      sectors.set(sector.id, toRef(sector));
      for (const jobTitle of sector.jobTitles ?? []) jobTitles.set(jobTitle.id, toRef(jobTitle));
    }
  }

  const sorted = (map) => [...map.values()].sort(byName);

  return {
    properties: sorted(properties),
    sectors: sorted(sectors),
    jobTitles: sorted(jobTitles),
    tree: toTree(options.properties),
  };
}
