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
//
// Os colaboradores seguem a proporcao real da rede: cerca de 1600 nos setores
// operacionais dos hoteis, cerca de 200 nos setores das sedes e poucos nos de
// apoio. O Comercial nao e um setor so: se divide em Atendimento, Tarifario,
// Consistencia e Grupos e Eventos, todos nas sedes.
const SECTOR_SEEDS = [
  // Hoteis: 1600 colaboradores.
  ["Recepção", "operational", "hotels", 70, 460, "active"],
  ["Governança", "operational", "hotels", 68, 540, "active"],
  ["Copa", "operational", "hotels", 66, 420, "active"],
  ["Reservas", "operational", "hotels", 64, 120, "active"],
  ["Manutenção", "support", "hotels", 61, 18, "active"],
  ["Eventos", "operational", "hotels", 22, 60, "active"],
  ["Lavanderia", "support", "hotels", 18, 12, "active"],
  ["Tecnologia", "support", "both", 12, 14, "active"],
  // Sedes: 200 colaboradores.
  ["Atendimento", "administrative", "headquarters", 2, 48, "active"],
  ["Financeiro", "administrative", "headquarters", 2, 28, "active"],
  ["Grupos e Eventos", "administrative", "headquarters", 2, 26, "active"],
  ["Recursos Humanos", "administrative", "headquarters", 2, 26, "active"],
  ["Tarifário", "administrative", "headquarters", 2, 18, "active"],
  ["Consistência", "administrative", "headquarters", 2, 14, "active"],
  ["Compras", "administrative", "headquarters", 2, 14, "active"],
  ["Contabilidade", "administrative", "headquarters", 2, 10, "active"],
  ["Operações", "support", "headquarters", 2, 6, "active"],
  ["Controladoria", "administrative", "headquarters", 1, 10, "active"],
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
