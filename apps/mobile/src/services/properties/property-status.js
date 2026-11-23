// Status de uma propriedade.
//
// Modulo folha, sem imports: e a fonte unica do vocabulario e dos rotulos, usada
// pelas fixtures, pela fachada, pelo card da listagem e pelo formulario. Antes
// cada lado escrevia o proprio rotulo, e os dois ja tinham divergido na
// grafia.

export const PROPERTY_STATUS = Object.freeze({
  ACTIVE: "active",
  IMPLEMENTATION: "implementation",
  INACTIVE: "inactive",
});

export const PROPERTY_STATUS_LABELS = Object.freeze({
  [PROPERTY_STATUS.ACTIVE]: "Ativa",
  [PROPERTY_STATUS.IMPLEMENTATION]: "Em implantação",
  [PROPERTY_STATUS.INACTIVE]: "Inativa",
});

export const PROPERTY_STATUS_VALUES = Object.freeze(
  Object.values(PROPERTY_STATUS),
);

export function isPropertyStatus(value) {
  return PROPERTY_STATUS_VALUES.includes(value);
}
