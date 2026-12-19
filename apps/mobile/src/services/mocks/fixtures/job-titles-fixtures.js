import { sectorIdOf } from "./properties-fixtures";

// Catálogo de cargos (`JobTitle`, ADR-020). Cargo é posição organizacional e não
// se confunde com o papel de autorização (`roles` da sessão).

export const JOB_TITLES_PAGE_SIZE = 20;
export const JOB_TITLES_MAX_PAGE_SIZE = 100;

export const JOB_TITLE_STATUS = Object.freeze({
  ACTIVE: "active",
  INACTIVE: "inactive",
});

// Valores de `status` em `listJobTitles` (`StatusFilter` do contrato): `all` é
// a opção "Todas" da lista, sem filtro de situação (SPEC-007, D1).
export const JOB_TITLE_STATUS_FILTER = Object.freeze({
  ALL: "all",
  ...JOB_TITLE_STATUS,
});

// Busca reservada que dispara o erro interno determinístico; como nome no
// cadastro ou na edição, dispara o mesmo erro ao salvar.
export const MOCK_JOB_TITLE_ERROR_NAME = "erro";

// Ocupantes ativos e convites pendentes de cada cargo, em qualquer setor com
// colaboradores. Só os ocupantes bloqueiam a inativação do cargo (RN-ORG-84) e a
// retirada dele da lista de um setor (RN-ORG-203); os convites são cancelados
// quando a operação é concluída (ADR-052). São sintéticos: não saem dos usuários
// do mock.
export const MOCK_JOB_TITLE_LINKED_USERS = Object.freeze({
  "job-title-receptionist": Object.freeze({ linkedUsersCount: 6, pendingInvitationsCount: 0 }),
  "job-title-room-attendant": Object.freeze({ linkedUsersCount: 12, pendingInvitationsCount: 1 }),
  "job-title-concierge": Object.freeze({ linkedUsersCount: 0, pendingInvitationsCount: 1 }),
});

// Prévia fictícia de "Colaboradores vinculados" e máximo de propriedades em que um
// cargo aparece ocupado (SPEC-011).
export const MOCK_JOB_TITLE_LINKED_PEOPLE = Object.freeze([
  Object.freeze({ id: "user-preview-1", name: "Adriana Almeida", propertyName: "Hotel Curitiba Centro" }),
  Object.freeze({ id: "user-preview-2", name: "Bruno Dias", propertyName: "Hotel Curitiba Centro" }),
  Object.freeze({ id: "user-preview-3", name: "Carla Nunes", propertyName: "Sede Administrativa" }),
]);
export const MOCK_JOB_TITLE_PROPERTIES = 3;

// Interruptor do Serviço de Usuários fora do ar, para os números do cargo (SPEC-011)
// e para a inativação: com ele desligado, `inactivateJobTitle` responde 503 e nada muda (SPEC-007,
// D12). PENDENTE: a SPEC-006 tem o mesmo interruptor para setores, em
// `sectors-fixtures.js`; o segundo merge pode juntar os dois.
let usersServiceAvailable = true;

export function setMockJobTitleUsersServiceAvailable(available) {
  usersServiceAvailable = Boolean(available);
}

export function isMockJobTitleUsersServiceAvailable() {
  return usersServiceAvailable;
}

// [id, nome, descrição, cargo superior, status, setores que listam o cargo]
//
// Os setores não fazem parte de `JobTitle`: servem só ao filtro `sectorType`,
// que considera os setores que listam o cargo (TASK-ORG-017).
const JOB_TITLE_SEEDS = [
  ["hotel-manager", "Gerente Geral", "Responde pela operação da unidade.", null, "active", []],
  ["reception-manager", "Gerente de Recepção", "Coordena a equipe da recepção.", "hotel-manager", "active", ["Recepção"]],
  ["receptionist", "Recepcionista", "Atende hóspedes na recepção.", "reception-manager", "active", ["Recepção"]],
  ["concierge", "Concierge", "Orienta hóspedes sobre serviços e passeios.", "reception-manager", "active", ["Recepção"]],
  ["housekeeping-supervisor", "Supervisora de Governança", "Organiza a limpeza dos apartamentos.", "hotel-manager", "active", ["Governança"]],
  ["room-attendant", "Camareira", "Arruma e limpa os apartamentos.", "housekeeping-supervisor", "active", ["Governança", "Lavanderia"]],
  ["kitchen-assistant", "Auxiliar de Copa", "Apoia o serviço de copa.", "hotel-manager", "active", ["Copa"]],
  ["maintenance-technician", "Técnico de Manutenção", "Faz a manutenção predial.", "hotel-manager", "active", ["Manutenção"]],
  ["financial-analyst", "Analista Financeiro", "Acompanha contas a pagar e a receber.", null, "active", ["Financeiro", "Contabilidade"]],
  ["hr-analyst", "Analista de Recursos Humanos", "Cuida de admissões e benefícios.", null, "active", ["Recursos Humanos"]],
  ["it-support", "Analista de Suporte", "Atende chamados de tecnologia.", null, "active", ["Tecnologia"]],
  ["reservations-agent", "Agente de Reservas", "Registra e altera reservas.", null, "active", ["Reservas"]],
  ["night-auditor", "Auditor Noturno", "Fecha o caixa do dia.", "reception-manager", "inactive", ["Recepção"]],
];

export const MOCK_JOB_TITLES = Object.freeze(
  JOB_TITLE_SEEDS.map(
    ([key, name, description, parentKey, status, sectorNames], index) =>
      Object.freeze({
        id: `job-title-${key}`,
        // Código interno (RN-ORG-88): existe no contrato, mas não vai para a tela.
        code: `CAR-${String(index + 1).padStart(4, "0")}`,
        name,
        description,
        parentJobTitleId: parentKey ? `job-title-${parentKey}` : null,
        status,
        // Última alteração do cargo, em UTC (SPEC-007, D2).
        updatedAt: `2026-11-${String(index + 1).padStart(2, "0")}T13:00:00.000Z`,
        sectorIds: Object.freeze(sectorNames.map(sectorIdOf)),
      }),
  ),
);
