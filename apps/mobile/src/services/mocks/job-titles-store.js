import { MOCK_JOB_TITLE_LINKED_USERS, MOCK_JOB_TITLES } from "./fixtures/job-titles-fixtures";

// Catálogo de cargos vigente no mock de cliente (ADR-021): os das fixtures mais
// os cadastrados e editados na execução atual. A edição de cargo não tem
// controle otimista (TASK-DOC-042), por isso não há versão. O estado vive só em
// memória. Cada gravação renova `updatedAt`, como o servidor (SPEC-007, D2).

const createdJobTitles = [];
const jobTitleOverrides = new Map();
// Cargos cujos convites pendentes já foram cancelados (ADR-052).
const cancelledInvitations = new Set();

/** Cargos vigentes, sem os setores que os listam (`sector-job-titles-store`). */
export function allJobTitleRecords() {
  return [...createdJobTitles, ...MOCK_JOB_TITLES].map((jobTitle) => {
    const current = jobTitleOverrides.get(jobTitle.id) ?? jobTitle;
    const { sectorIds, ...record } = current;
    return record;
  });
}

export function findJobTitleRecord(id) {
  return allJobTitleRecords().find((jobTitle) => jobTitle.id === id);
}

/** Código interno sequencial e nunca reutilizado (RN-ORG-88 e RN-ORG-109). */
function nextJobTitleCode() {
  const sequence = MOCK_JOB_TITLES.length + createdJobTitles.length + 1;
  return `CAR-${String(sequence).padStart(4, "0")}`;
}

/** Grava um cargo novo, ativo (RN-ORG-106). */
export function addJobTitleRecord({ name, description, parentJobTitleId }) {
  const jobTitle = Object.freeze({
    id: `job-title-novo-${createdJobTitles.length + 1}`,
    code: nextJobTitleCode(),
    name,
    ...(description ? { description } : {}),
    parentJobTitleId: parentJobTitleId ?? null,
    status: "active",
    updatedAt: new Date().toISOString(),
  });

  createdJobTitles.unshift(jobTitle);

  return jobTitle;
}

export function saveJobTitleRecord(current, changes) {
  const jobTitle = Object.freeze({
    ...current,
    ...changes,
    updatedAt: new Date().toISOString(),
  });

  jobTitleOverrides.set(jobTitle.id, jobTitle);

  return jobTitle;
}

/** Cargos diretamente abaixo do informado, ativos e inativos (SPEC-010, D7). */
export function subordinatesOf(id) {
  return allJobTitleRecords().filter((jobTitle) => jobTitle.parentJobTitleId === id);
}

/**
 * Passa os cargos diretamente abaixo ao superior do cargo que sai de uso, ou ao
 * topo quando ele não tem superior (ADR-052; SPEC-010, D7).
 */
export function relinkSubordinates(removed) {
  subordinatesOf(removed.id).forEach((jobTitle) =>
    saveJobTitleRecord(jobTitle, { parentJobTitleId: removed.parentJobTitleId ?? null }),
  );
}

/** Ocupantes ativos e convites ainda pendentes do cargo. */
export function jobTitleUsage(id) {
  const { linkedUsersCount = 0, pendingInvitationsCount = 0 } =
    MOCK_JOB_TITLE_LINKED_USERS[id] ?? {};

  return {
    linkedUsersCount,
    pendingInvitationsCount: cancelledInvitations.has(id) ? 0 : pendingInvitationsCount,
  };
}

/** Cancela os convites pendentes do cargo e devolve quantos eram. */
export function cancelJobTitleInvitations(id) {
  const { pendingInvitationsCount } = jobTitleUsage(id);

  cancelledInvitations.add(id);

  return pendingInvitationsCount;
}

/** Volta ao estado das fixtures. Usado pelos testes. */
export function resetJobTitles() {
  createdJobTitles.length = 0;
  jobTitleOverrides.clear();
  cancelledInvitations.clear();
}
