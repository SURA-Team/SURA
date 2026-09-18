export const SECTORS_PAGE_SIZE = 6;

// Onde o setor existe. `both` e o setor que aparece tanto em hoteis quanto em
// sedes administrativas.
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
// A ordem e a do alcance, do maior para o menor: e a mesma que o grafico de
// presenca mostra, entao a listagem e o grafico contam a mesma historia.
const SECTOR_SEEDS = [
  ["Recepção", "operational", "hotels", 70, 999, "active"],
  ["Governança", "operational", "hotels", 68, 420, "active"],
  ["Comercial", "administrative", "both", 2, 84, "active"],
  ["Tecnologia", "support", "both", 2, 30, "active"],
  ["Financeiro", "administrative", "headquarters", 2, 21, "active"],
  ["Contabilidade", "administrative", "headquarters", 2, 4, "active"],
  ["Reservas", "operational", "hotels", 64, 188, "active"],
  ["Manutenção", "support", "hotels", 61, 240, "active"],
  ["Alimentos e Bebidas", "operational", "hotels", 58, 612, "active"],
  ["Eventos", "operational", "hotels", 22, 96, "active"],
  ["Recursos Humanos", "administrative", "both", 12, 58, "active"],
  ["Compras", "administrative", "headquarters", 2, 12, "active"],
  ["Jurídico", "administrative", "headquarters", 1, 6, "active"],
  ["Controladoria", "administrative", "headquarters", 1, 5, "active"],
  ["Operações", "support", "headquarters", 2, 18, "active"],
  ["Lavanderia", "support", "hotels", 18, 72, "active"],
  ["Segurança Patrimonial", "support", "both", 9, 41, "active"],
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
