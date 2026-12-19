import { sectorIdOf } from "./properties-fixtures";

export const SECTORS_PAGE_SIZE = 6;

// Valores de `SectorPresence`. A presença é uma lista: um setor pode existir em
// hotéis e em sedes, e um setor sem vínculo tem lista vazia (ADR-017).
export const SECTOR_PRESENCE = Object.freeze({
  HOTELS: "hotels",
  HEADQUARTERS: "headquarters",
});

export const SECTOR_PRESENCE_OPTIONS = Object.freeze([
  Object.freeze({ label: "Hotéis", value: SECTOR_PRESENCE.HOTELS }),
  Object.freeze({ label: "Sedes", value: SECTOR_PRESENCE.HEADQUARTERS }),
]);

// Tipo de propriedade (`PropertyType`) que dá cada valor de presença.
export const PRESENCE_BY_PROPERTY_TYPE = Object.freeze({
  hotel: SECTOR_PRESENCE.HOTELS,
  headquarters: SECTOR_PRESENCE.HEADQUARTERS,
});

export const SECTOR_TYPE_OPTIONS = Object.freeze([
  Object.freeze({ label: "Operacional", value: "operational" }),
  Object.freeze({ label: "Administrativo", value: "administrative" }),
  Object.freeze({ label: "Suporte", value: "support" }),
]);

export const SECTOR_STATUS = Object.freeze({
  ACTIVE: "active",
  INACTIVE: "inactive",
});

// Busca reservada que dispara o erro interno determinístico do relatório; como
// nome no cadastro ou na edição, dispara o mesmo erro ao salvar.
export const MOCK_SECTOR_ERROR_NAME = "erro";

// Interruptor do Serviço de Usuários fora do ar no mock de setores (SPEC-006,
// D8): contagens e ranking de colaboradores nulos, como o `org-api` devolve.
// Só os testes o ligam; o padrão é disponível.
let mockUsersServiceAvailable = true;

export function setMockUsersServiceAvailable(available) {
  mockUsersServiceAvailable = Boolean(available);
}

export function isMockUsersServiceAvailable() {
  return mockUsersServiceAvailable;
}

// Salvar a edição com este nome simula outra pessoa salvando antes: a resposta
// é o HTTP 412 `PRECONDITION_FAILED` do controle otimista (ADR-017).
export const MOCK_SECTOR_CONFLICT_NAME = "conflito";

// Convites pendentes de cada setor, por propriedade. Não bloqueiam a inativação
// do setor nem a retirada dele de um tipo: são cancelados quando a operação é
// concluída (ADR-052). Qualidade não tem colaboradores nem tipo: a inativação
// dela, ou a retirada depois de incluída em Hotéis, conclui e os cancela. São
// sintéticos: não saem dos usuários do mock.
export const MOCK_SECTOR_PENDING_INVITATIONS = Object.freeze({
  "sector-recepcao": Object.freeze({ "property-4": 2, "property-8": 1 }),
  "sector-qualidade": Object.freeze({ "property-4": 1, "property-9": 1 }),
});

// Incluir este setor neste tipo simula outra pessoa salvando antes: HTTP 412.
export const MOCK_TYPE_SECTORS_CONFLICT = Object.freeze({
  type: "headquarters",
  sectorId: "sector-qualidade",
});

// Retirar este setor deste tipo simula o Serviço de Usuários indisponível na
// contagem: HTTP 503 `SERVICE_UNAVAILABLE`, sem aplicar nada (SPEC-008).
export const MOCK_TYPE_SECTORS_UNAVAILABLE = Object.freeze({
  type: "headquarters",
  sectorId: "sector-juridico",
});

// Retirar este cargo deste setor simula o Serviço de Usuários indisponível:
// HTTP 503 `SERVICE_UNAVAILABLE`, sem aplicar nada (SPEC-008).
export const MOCK_SECTOR_JOB_TITLES_UNAVAILABLE = Object.freeze({
  sectorId: "sector-copa",
  jobTitleId: "job-title-kitchen-assistant",
});

// [nome, tipo, colaboradores, status]
// Presença e número de propriedades não ficam aqui: são derivados dos setores de
// cada tipo de propriedade (`property-type-sectors-store.js`), como no ADR-017.
const SECTOR_SEEDS = [
  // Hoteis: 1600 colaboradores.
  ["Recepção", "operational", 700, "active"],
  ["Governança", "operational", 360, "active"],
  ["Copa", "operational", 540, "active"],
  // Manutenção existe em hotéis e em sedes.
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
  // Ativo e sem vínculo com tipo algum: presença vazia, estado válido.
  ["Qualidade", "administrative", 0, "active"],
  ["Marketing", "administrative", 0, "inactive"],
];

export const MOCK_SECTORS = Object.freeze(
  SECTOR_SEEDS.map(([name, type, collaboratorsCount, status], index) =>
    Object.freeze({
      id: sectorIdOf(name),
      // Código interno (RN-ORG-66): existe no contrato, mas não vai para a tela.
      code: `SET-${String(index + 1).padStart(4, "0")}`,
      name,
      type,
      collaboratorsCount,
      status,
    }),
  ),
);
