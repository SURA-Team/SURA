import { MOCK_PROPERTIES } from "./properties-fixtures";

export const SECTORS_PAGE_SIZE = 6;

// Um setor existe so em hoteis ou so em sedes.
export const SECTOR_PRESENCE = Object.freeze({
  HOTELS: "hotels",
  HEADQUARTERS: "headquarters",
});

export const SECTOR_PRESENCE_OPTIONS = Object.freeze([
  Object.freeze({ label: "Hotéis", value: SECTOR_PRESENCE.HOTELS }),
  Object.freeze({ label: "Sedes", value: SECTOR_PRESENCE.HEADQUARTERS }),
]);

export const SECTOR_TYPE_OPTIONS = Object.freeze([
  Object.freeze({ label: "Operacional", value: "operational" }),
  Object.freeze({ label: "Administrativo", value: "administrative" }),
  Object.freeze({ label: "Apoio", value: "support" }),
]);

export const SECTOR_STATUS = Object.freeze({
  ACTIVE: "active",
  INACTIVE: "inactive",
});

// Nome reservado que dispara o erro interno deterministico nas escritas.
export const MOCK_SECTOR_ERROR_NAME = "erro";

// [nome, tipo, colaboradores, status]
//
// Proporcao da rede: ~1600 colaboradores nos hoteis, ~200 nas sedes e poucos no
// apoio. O Comercial se divide em Atendimento, Tarifario, Consistencia e Grupos
// e Eventos. Presenca e numero de propriedades saem de `MOCK_PROPERTIES`.
const SECTOR_SEEDS = [
  // Hoteis: 1600 colaboradores.
  ["Recepção", "operational", 700, "active"],
  ["Governança", "operational", 360, "active"],
  ["Copa", "operational", 540, "active"],
  ["Manutenção", "support", 18, "active"],
  ["Lavanderia", "support", 12, "active"],
  // Sedes: 200 colaboradores.
  ["Tecnologia", "support", 14, "active"],
  ["Atendimento", "administrative", 40, "active"],
  ["Financeiro", "administrative", 24, "active"],
  ["Grupos e Eventos", "administrative", 20, "active"],
  ["Reservas", "administrative", 24, "active"],
  ["Recursos Humanos", "administrative", 22, "active"],
  ["Tarifário", "administrative", 14, "active"],
  ["Consistência", "administrative", 12, "active"],
  ["Compras", "administrative", 12, "active"],
  ["Eventos", "administrative", 10, "active"],
  ["Contabilidade", "administrative", 8, "active"],
  ["Operações", "support", 6, "active"],
  ["Controladoria", "administrative", 8, "active"],
  ["Jurídico", "administrative", 6, "active"],
  ["Marketing", "administrative", 0, "inactive"],
];

/** Propriedades que listam o setor e o tipo delas; `null` sem nenhuma. */
function presenceOf(name) {
  const properties = MOCK_PROPERTIES.filter((property) =>
    property.sectors.includes(name),
  );
  const type = properties[0]?.type;
  let presence = null;

  if (type === "hotel") presence = SECTOR_PRESENCE.HOTELS;
  else if (type === "headquarters") presence = SECTOR_PRESENCE.HEADQUARTERS;

  return { presence, propertiesCount: properties.length };
}

function slugOf(name) {
  return name
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

export const MOCK_SECTORS = Object.freeze(
  SECTOR_SEEDS.map(([name, type, collaboratorsCount, status]) =>
    Object.freeze({
      id: `sector-${slugOf(name)}`,
      name,
      type,
      ...presenceOf(name),
      collaboratorsCount,
      status,
    }),
  ),
);
