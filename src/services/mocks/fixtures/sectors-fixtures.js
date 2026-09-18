export const SECTORS_PAGE_SIZE = 6;

// Onde o setor existe; `both` e hoteis e sedes.
export const SECTOR_PRESENCE = Object.freeze({
  HOTELS: "hotels",
  HEADQUARTERS: "headquarters",
  BOTH: "both",
});

export const SECTOR_PRESENCE_OPTIONS = Object.freeze([
  Object.freeze({ label: "Hotéis", value: SECTOR_PRESENCE.HOTELS }),
  Object.freeze({ label: "Sedes", value: SECTOR_PRESENCE.HEADQUARTERS }),
  Object.freeze({ label: "Hotéis e sedes", value: SECTOR_PRESENCE.BOTH }),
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

// [nome, tipo, presenca, propriedades, colaboradores, status]
//
// Proporcao da rede: ~1600 colaboradores nos hoteis, ~200 nas sedes e poucos no
// apoio. O Comercial se divide em Atendimento, Tarifario, Consistencia e Grupos
// e Eventos.
const SECTOR_SEEDS = [
  // Hoteis: 1600 colaboradores.
  ["Recepção", "operational", "hotels", 70, 700, "active"],
  ["Governança", "operational", "hotels", 68, 360, "active"],
  ["Copa", "operational", "hotels", 66, 540, "active"],
  ["Manutenção", "support", "hotels", 61, 18, "active"],
  ["Lavanderia", "support", "hotels", 18, 12, "active"],
  ["Tecnologia", "support", "both", 12, 14, "active"],
  // Sedes: 200 colaboradores.
  ["Atendimento", "administrative", "headquarters", 2, 40, "active"],
  ["Financeiro", "administrative", "headquarters", 2, 24, "active"],
  ["Grupos e Eventos", "administrative", "headquarters", 2, 20, "active"],
  ["Reservas", "administrative", "headquarters", 2, 24, "active"],
  ["Recursos Humanos", "administrative", "headquarters", 2, 22, "active"],
  ["Tarifário", "administrative", "headquarters", 2, 14, "active"],
  ["Consistência", "administrative", "headquarters", 2, 12, "active"],
  ["Compras", "administrative", "headquarters", 2, 12, "active"],
  ["Eventos", "administrative", "headquarters", 2, 10, "active"],
  ["Contabilidade", "administrative", "headquarters", 2, 8, "active"],
  ["Operações", "support", "headquarters", 2, 6, "active"],
  ["Controladoria", "administrative", "headquarters", 1, 8, "active"],
  ["Jurídico", "administrative", "headquarters", 1, 6, "active"],
  ["Marketing", "administrative", "headquarters", 0, 0, "inactive"],
];

function slugOf(name) {
  return name
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

export const MOCK_SECTORS = Object.freeze(
  SECTOR_SEEDS.map(
    ([name, type, presence, propertiesCount, collaboratorsCount, status]) =>
      Object.freeze({
        id: `sector-${slugOf(name)}`,
        name,
        type,
        presence,
        propertiesCount,
        collaboratorsCount,
        status,
      }),
  ),
);
