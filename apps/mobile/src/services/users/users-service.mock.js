import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { mockLatency } from "../mocks/mock-latency";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import {
  INVITATION_VALIDITY_MS,
  INVITATIONS_PAGE_SIZE,
  MOCK_ADDRESSES,
  MOCK_ADMIN_USER_EMAILS,
  MOCK_ALREADY_ACCEPTED_EMAIL,
  MOCK_CANCEL_FAILURE_EMAIL,
  MOCK_INACTIVATION_UNAVAILABLE_EMAIL,
  MOCK_INVITATION_SCOPES,
  MOCK_JOB_TITLE_PARENT_IDS,
  MOCK_SCOPE_JOB_TITLE_IDS,
  MOCK_INVITE_FAILURE_PREFIX,
  MOCK_JOB_TITLE_WITHOUT_ROLES_ID,
  MOCK_JOB_TITLE_WITHOUT_ROLES_PREFIX,
  MOCK_REACTIVATION_UNAVAILABLE_EMAIL,
  MOCK_PROFILE_PHOTO_LATE_REJECTED_PATTERN,
  MOCK_PROFILE_PHOTO_VERIFYING_PATTERN,
  MOCK_REGISTRATION_FAILURE_PREFIX,
  MOCK_RESEND_FAILURE_EMAIL,
  MOCK_STRUCTURE,
  MOCK_TRANSFER_OUT_OF_REACH_EMAIL,
  USERS_PAGE_SIZE,
  buildInitialUsers,
  inviterFor,
  mockAccountNameOf,
} from "../mocks/fixtures/users-fixtures";
import {
  MOCK_FILE_REJECTED_PATTERN,
  MOCK_FILE_UPLOAD_FAILURE_PATTERN,
} from "../mocks/fixtures/files-fixtures";
import { isAcceptedImageContentType } from "../files/file-rules";
import {
  PENDING_INVITATION_FILTER,
  PENDING_INVITATION_STATUSES,
  TRANSFERABLE_USER_STATUSES,
  USER_STATUS,
  isPendingInvitation,
} from "./user-status";
import {
  EMAIL_PATTERN,
  MIN_ADMISSION_DATE,
  isValidCpf,
  normalizeEmail,
  onlyDigits,
  todayIsoDate,
} from "./user-input";
import { normalizePhone, normalizePostalCode } from "../validation/brazilian-formats";
import { propertyManagerIdOf } from "../mocks/fixtures/property-form-fixtures";
import { toFilterOptions, toInvitationOptions, toTransferOptions } from "./structure-options";
import {
  applyUserPropertyManagerChange,
  checkUserPropertyManagerChange,
} from "../properties/properties-service.mock";

// Implementação local do Serviço de Usuários (contrato de Usuários). Guarda as
// alterações em memória: recarregar o aplicativo volta ao estado inicial.

let users = buildInitialUsers();
// E-mails cujo convite ou autocadastro já falhou uma vez nesta execução.
const failedInviteEmails = new Set();
const failedRegistrationEmails = new Set();
// Última reativação de cada usuário, `{ key, link, response }`: sem `response`,
// ela falhou no meio e espera a repetição com a mesma chave (ADR-056).
const reactivations = new Map();
// Reativados que ainda não trocaram a senha temporária.
const temporaryPasswordUserIds = new Set();
// Recusas por CPF em uso no autocadastro, por usuário (ADR-057):
// `{ count, windowStartedAt }`, como as colunas `cpf_refusals_*` do servidor.
const cpfRefusals = new Map();

/** Volta ao estado inicial das fixtures. Só para os testes automatizados. */
export function resetUsersMock() {
  users = buildInitialUsers();
  failedInviteEmails.clear();
  failedRegistrationEmails.clear();
  reactivations.clear();
  temporaryPasswordUserIds.clear();
  cpfRefusals.clear();
  rejectedPhotoIds.clear();
  lateRejectedPhotoIds.clear();
  verifyingPhotoIds.clear();
  failedPhotoUploads.clear();
}

const ISO_DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
// `lookupAddressByPostalCode` (ADR-027): 8 dígitos, com ou sem hífen.
const LOOKUP_POSTAL_CODE_PATTERN = /^\d{5}-?\d{3}$/;
// CEP que simula o Serviço de Usuários fora do ar na consulta (USR 17.10).
const MOCK_UNAVAILABLE_POSTAL_CODE = "99999503";

function error(status, code, message, details) {
  return new ApiRequestError(message, { status, code, details });
}

function forbidden(permission) {
  return error(403, "FORBIDDEN", "Você não tem permissão para realizar esta ação.", {
    permission,
  });
}

/** `details.reason` só nos campos da SPEC-021 (CEP e telefone). */
function validationError(field, reason) {
  return error(
    400,
    "VALIDATION_ERROR",
    "Um ou mais campos são inválidos.",
    reason ? { field, reason } : { field },
  );
}

function userNotFound() {
  return error(404, "USER_NOT_FOUND", "Usuário não encontrado.");
}

function serviceUnavailable() {
  return error(503, "SERVICE_UNAVAILABLE", "Serviço temporariamente indisponível. Tente novamente.");
}

function invalidState() {
  return error(
    409,
    "USER_INVALID_STATE",
    "Esta ação não está disponível para a situação atual do usuário.",
  );
}

function hasPermission(context, permission) {
  return findPermissionsByRoles(context?.roles).includes(permission);
}

function requirePermission(context, permission) {
  if (!hasPermission(context, permission)) throw forbidden(permission);
}

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

const collator = new Intl.Collator("pt-BR");

function paginate(items, page, pageSize) {
  const totalItems = items.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(Number(page) || 1, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    items: items.slice(start, start + pageSize),
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}

/** Dados pessoais completos: com a permissão ou da própria pessoa (ADR-055). */
function canSeeFullData(user, context) {
  return (
    hasPermission(context, PERMISSIONS.USERS_PERSONAL_DATA_READ) || user.id === context?.userId
  );
}

// Máscaras do ADR-055, item 4. Sem o dado, ou fora do formato, devolvem
// `undefined`, e o campo mascarado é omitido, como no servidor.

/** `52998224725` → `***.982.247-**`. */
function maskCpf(cpf) {
  const match = /^\d{3}(\d{3})(\d{3})\d{2}$/.exec(cpf ?? "");

  return match ? `***.${match[1]}.${match[2]}-**` : undefined;
}

/** `adriana@exemplo.com` → `a***@exemplo.com`. */
function maskEmail(email) {
  const match = /^([^@])[^@]*(@.+)$/.exec(email ?? "");

  return match ? `${match[1]}***${match[2]}` : undefined;
}

/** `41999998888` → `(41) *****-8888`; `4133334444` → `(41) ****-4444`. */
function maskPhone(phone) {
  const match = /^(\d{2})(\d{4,5})(\d{4})$/.exec(phone ?? "");

  return match ? `(${match[1]}) ${"*".repeat(match[2].length)}-${match[3]}` : undefined;
}

/**
 * Usuário com o e-mail completo (`UserWithEmail` do contrato), das respostas do
 * próprio perfil e dos convites. CPF e endereço de outro
 * usuário só com `users.personalData.read`; sem ela, os campos são omitidos, e
 * os documentos vêm vazios.
 */
function present(user, context) {
  const copy = {
    ...user,
    officialLink: user.officialLink ? { ...user.officialLink } : undefined,
    address: user.address ? { ...user.address } : undefined,
    invitation: user.invitation ? { ...user.invitation } : undefined,
    documentFileIds: [...user.documentFileIds],
  };

  if (!canSeeFullData(user, context)) {
    delete copy.cpf;
    delete copy.address;
    copy.documentFileIds = [];
  }

  for (const key of Object.keys(copy)) {
    if (copy[key] === undefined) delete copy[key];
  }

  return copy;
}

/**
 * Usuário de `listUsers`, `getUser`, `inactivateUser` e `transferUser` (`User`
 * do contrato, SPEC-018, D3): a
 * quem não pode ver os dados completos, o CPF, o e-mail e o telefone vêm só
 * mascarados (ADR-055).
 */
function presentMasked(user, context) {
  const copy = present(user, context);
  if (canSeeFullData(user, context)) return copy;

  delete copy.email;
  delete copy.phone;

  const masked = {
    maskedEmail: maskEmail(user.email),
    maskedCpf: maskCpf(user.cpf),
    maskedPhone: maskPhone(user.phone),
  };
  for (const [key, value] of Object.entries(masked)) {
    if (value) copy[key] = value;
  }

  return copy;
}

// Situações que contam como vínculo com a propriedade; os convites pendentes
// são os de `PENDING_INVITATION_STATUSES`. A lista sem filtro de situação
// mostra os dois grupos e os convites cancelados (`matchesStatus`).
const LINKED_STATUSES = Object.freeze([
  USER_STATUS.ACTIVE,
  USER_STATUS.BLOCKED,
  USER_STATUS.REGISTRATION_PENDING,
]);

/**
 * Usuários com vínculo e convites pendentes de uma propriedade, pelo estado
 * atual deste mock. É a fonte do `collaboratorsCount` e do bloqueio da
 * inativação no mock de propriedades, para que batam com a lista de usuários
 * filtrada pela propriedade ("Ver colaboradores"; SPEC-005, D9).
 */
export function countPropertyLinks(propertyId) {
  const ofProperty = users.filter((user) => user.officialLink?.property.id === propertyId);

  return {
    linkedUsersCount: ofProperty.filter((user) => LINKED_STATUSES.includes(user.status)).length,
    pendingInvitationsCount: ofProperty.filter((user) =>
      PENDING_INVITATION_STATUSES.includes(user.status),
    ).length,
  };
}

/**
 * Colaboradores com vínculo na propriedade, no formato `LinkedUser`, para
 * `listPropertyLinkedUsers` do mock de propriedades (SPEC-018). Sem os convites,
 * por nome crescente e com quem ainda não tem nome por último. `search` procura
 * só no nome, e o e-mail só vem com `users.personalData.read`.
 */
export function listPropertyUserLinks(propertyId, { page, pageSize, search = "" }, context = {}) {
  const normalizedSearch = normalizeSearchValue(search);
  const showsEmail = hasPermission(context, PERMISSIONS.USERS_PERSONAL_DATA_READ);
  const links = users
    .filter(
      (user) =>
        user.officialLink?.property.id === propertyId &&
        LINKED_STATUSES.includes(user.status) &&
        normalizeSearchValue(user.name).includes(normalizedSearch),
    )
    .sort((a, b) => {
      if (!a.name || !b.name) return Number(!a.name) - Number(!b.name);
      return collator.compare(a.name, b.name);
    });
  const result = paginate(links, page, pageSize);

  return {
    ...result,
    items: result.items.map((user) => ({
      id: user.id,
      ...(user.name ? { name: user.name } : {}),
      ...(showsEmail ? { email: user.email } : {}),
      sector: { ...user.officialLink.sector },
      jobTitle: { ...user.officialLink.jobTitle },
    })),
  };
}

/** Até três colaboradores da propriedade, por nome, para os avatares (SPEC-011). */
export function previewPropertyLinks(propertyId) {
  return users
    .filter(
      (user) =>
        user.officialLink?.property.id === propertyId &&
        LINKED_STATUSES.includes(user.status) &&
        user.name,
    )
    .sort((a, b) => a.name.localeCompare(b.name, "pt-BR"))
    .slice(0, 3)
    .map(({ id, name }) => ({ id, name }));
}

/** Colaboradores do cargo no setor, somados nas propriedades (SPEC-011). */
export function countSectorJobTitleLinks(sectorId, jobTitleId) {
  return users.filter(
    (user) =>
      user.officialLink?.sector.id === sectorId &&
      user.officialLink?.jobTitle?.id === jobTitleId &&
      LINKED_STATUSES.includes(user.status),
  ).length;
}

/**
 * Cancela os convites pendentes da propriedade inativada e devolve quantos eram
 * (ADR-052; SPEC-010, D19). Só o mock de propriedades a usa: no servidor, é a
 * operação interna `cancelPendingInvitations`.
 */
export function cancelPropertyPendingInvitations(propertyId) {
  const pending = users.filter(
    (user) =>
      user.officialLink?.property.id === propertyId &&
      PENDING_INVITATION_STATUSES.includes(user.status),
  );

  pending.forEach((user) => {
    user.status = USER_STATUS.INVITATION_CANCELLED;
  });

  return pending.length;
}

/** O usuário pelo id, em qualquer situação, inclusive o convite cancelado. */
function findVisibleUser(id) {
  const normalizedId = String(id ?? "").trim();
  const user = users.find((item) => item.id === normalizedId);
  if (!user) throw userNotFound();

  return user;
}

function matchesStatus(user, status) {
  // Sem filtro de situação, só os inativos não aparecem (`RN-ORG-167`; DEC-072
  // q6).
  if (!status || status.length === 0) return user.status !== USER_STATUS.INACTIVE;

  return [].concat(status).some((value) =>
    value === PENDING_INVITATION_FILTER
      ? PENDING_INVITATION_STATUSES.includes(user.status)
      : value === user.status,
  );
}

function matchesFilters(user, filters) {
  const createdOn = user.createdAt.slice(0, 10);

  if (!matchesStatus(user, filters.status)) return false;

  // `role`: só o `admin` tem usuários no mock (ADR-030).
  if (filters.role && !(filters.role === "admin" && MOCK_ADMIN_USER_EMAILS.includes(user.email))) {
    return false;
  }
  if (filters.propertyId && user.officialLink?.property.id !== filters.propertyId) return false;
  if (filters.sectorId && user.officialLink?.sector.id !== filters.sectorId) return false;
  if (filters.jobTitleId && user.officialLink?.jobTitle.id !== filters.jobTitleId) return false;
  if (filters.createdFrom && createdOn < filters.createdFrom) return false;
  if (filters.createdTo && createdOn > filters.createdTo) return false;

  return true;
}

/**
 * Ordem da lista, como no servidor: pelo nome, com quem ainda não tem nome
 * sempre no fim, ou pela data de cadastro; o empate é resolvido pelo id.
 */
function compareUsers(a, b, sortBy, sortOrder) {
  const direction = sortOrder === "desc" ? -1 : 1;
  const byId = collator.compare(a.id, b.id);

  if (sortBy === "createdAt") {
    return direction * (Date.parse(a.createdAt) - Date.parse(b.createdAt)) || byId;
  }
  if (!a.name || !b.name) return Number(!a.name) - Number(!b.name) || byId;

  return (
    direction * collator.compare(normalizeSearchValue(a.name), normalizeSearchValue(b.name)) || byId
  );
}

/**
 * `listUsers`: página de usuários com a busca, os filtros e a ordem do
 * contrato. Sem `users.personalData.read`, a busca considera só o nome
 * (ADR-055, item 5).
 */
export async function listUsers(
  {
    page = 1,
    pageSize = USERS_PAGE_SIZE,
    search = "",
    filters = {},
    sortBy = "name",
    sortOrder = "asc",
  } = {},
  context = {},
) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_READ);

  if (filters.createdFrom && filters.createdTo && filters.createdFrom > filters.createdTo) {
    throw validationError("createdFrom");
  }

  const searchesEmail = hasPermission(context, PERMISSIONS.USERS_PERSONAL_DATA_READ);
  const normalizedSearch = normalizeSearchValue(search);
  const matches = users
    .filter((user) => matchesFilters(user, filters))
    .filter(
      (user) =>
        !normalizedSearch ||
        normalizeSearchValue(user.name).includes(normalizedSearch) ||
        (searchesEmail && normalizeSearchValue(user.email).includes(normalizedSearch)),
    )
    .sort((a, b) => compareUsers(a, b, sortBy, sortOrder));

  const result = paginate(matches, page, pageSize);

  return {
    ...result,
    items: result.items.map((user) => {
      // O gestor pode ser omitido na listagem.
      const { manager: _manager, ...item } = presentMasked(user, context);

      return item;
    }),
  };
}

/** `getUser`: detalhe do usuário, inclusive inativo. */
export async function getUser(id, context = {}) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_READ);

  return presentMasked(findVisibleUser(id), context);
}

/**
 * Mudança de vínculo para as operações internas de Estrutura Organizacional
 * (SPEC-013, research D5). No mock, o usuário é responsável pelo nome: as
 * fixtures de propriedades usam o mesmo identificador para a mesma pessoa.
 * Sem nome, como no convite pendente, ele não responde por nenhuma.
 */
function managerChangeOf(user, change) {
  return { userId: user.name ? propertyManagerIdOf(user.name) : "", ...change };
}

/**
 * `inactivateUser`: encerra o vínculo com o motivo obrigatório. Só responde
 * sucesso depois da "revogação" das sessões (ADR-025).
 *
 * Antes de iniciar, confere o efeito sobre os responsáveis da propriedade
 * (`checkUserPropertyManagerChange`): o único responsável é bloqueado com
 * `USER_IS_LAST_PROPERTY_MANAGER`, e o principal sem o novo principal em
 * `primaryManagers`, com `USER_IS_PRIMARY_PROPERTY_MANAGER`, sem alterar a
 * situação (SPEC-013, RN-USER-85 e RN-ORG-38). Depois, aplica o efeito, que
 * encerra as responsabilidades (RN-ORG-111).
 */
export async function inactivateUser(id, { reason, primaryManagers } = {}, context = {}) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_INACTIVATE);

  const user = findVisibleUser(id);

  const trimmedReason = String(reason ?? "").trim();
  if (!trimmedReason) throw validationError("reason");

  if (user.status === USER_STATUS.INACTIVE) {
    throw error(409, "USER_ALREADY_INACTIVE", "O usuário já está inativo.");
  }
  if (user.status === USER_STATUS.INVITATION_CANCELLED) throw invalidState();

  const change = managerChangeOf(user, { kind: "inactivation", primaryManagers });
  checkUserPropertyManagerChange(change);

  if (user.email === MOCK_INACTIVATION_UNAVAILABLE_EMAIL) throw serviceUnavailable();

  applyUserPropertyManagerChange(change);
  user.status = USER_STATUS.INACTIVE;
  user.inactivationReason = trimmedReason;
  delete user.officialLink;
  delete user.manager;

  return presentMasked(user, context);
}

/**
 * `transferUser`: troca o vínculo oficial na hora (ADR-016, TASK-USER-018).
 * Destino incompleto ou fora da estrutura volta `VALIDATION_ERROR` com o campo;
 * `roles` é obrigatório só na troca de cargo, sem o `admin`. Lista vazia volta
 * `USER_WITHOUT_ROLES`, exceto para quem tem o `admin`. O usuário de
 * `MOCK_INACTIVATION_UNAVAILABLE_EMAIL` simula a Auth API indisponível (503).
 * O mock não guarda os perfis do usuário, então `roles` só é validado. O
 * usuário de `MOCK_TRANSFER_OUT_OF_REACH_EMAIL` está fora do alcance (403).
 *
 * `expectedLink` (SPEC-018) é conferido logo depois do destino igual, e os dois
 * antes do destino na estrutura, como no servidor: repetir uma transferência já
 * feita volta `TRANSFER_SAME_DESTINATION`, e não `USER_LINK_CHANGED`.
 *
 * Responsáveis da propriedade (SPEC-013): na troca de propriedade, a
 * responsabilidade pela origem passa ao destino, como adicional. Os 409
 * `USER_IS_LAST_PROPERTY_MANAGER` e `USER_IS_PRIMARY_PROPERTY_MANAGER` não
 * mudam nada; o destino com 5 responsáveis vira aviso. Devolve
 * `{ user, warnings }`, como o `TransferEnvelope`.
 */
export async function transferUser(id, input = {}, context = {}) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_TRANSFER);

  const user = findVisibleUser(id);

  for (const field of ["propertyId", "sectorId", "jobTitleId"]) {
    if (!input[field]) throw validationError(field);
  }
  if (input.expectedLink !== undefined && !isCompleteLink(input.expectedLink)) {
    throw validationError("expectedLink");
  }

  if (user.status === USER_STATUS.INACTIVE) {
    throw error(409, "USER_ALREADY_INACTIVE", "O usuário está inativo.");
  }
  if (!TRANSFERABLE_USER_STATUSES.includes(user.status)) throw invalidState();

  const current = user.officialLink;
  if (isSameLink(current, input)) {
    throw error(409, "TRANSFER_SAME_DESTINATION", "O destino é igual ao vínculo atual.");
  }
  if (input.expectedLink && !isSameLink(current, input.expectedLink)) {
    throw error(
      409,
      "USER_LINK_CHANGED",
      "O vínculo do usuário mudou. Atualize os dados e tente de novo.",
    );
  }

  const jobTitleChanged = current?.jobTitle?.id !== input.jobTitleId;
  if (jobTitleChanged && !Array.isArray(input.roles)) throw validationError("roles");
  if (!jobTitleChanged && input.roles !== undefined) throw validationError("roles");
  if (input.roles?.includes("admin")) throw validationError("roles");
  if (
    jobTitleChanged &&
    input.roles.length === 0 &&
    !MOCK_ADMIN_USER_EMAILS.includes(user.email)
  ) {
    throw error(409, "USER_WITHOUT_ROLES", "O usuário precisa ter ao menos um perfil.");
  }

  const { property, sector, jobTitle } = findLinkInStructure(input);
  if (!property) throw validationError("propertyId");
  if (!sector) throw validationError("sectorId");
  if (!jobTitle) throw validationError("jobTitleId");

  if (user.email === MOCK_TRANSFER_OUT_OF_REACH_EMAIL) throw forbidden(PERMISSIONS.USERS_TRANSFER);

  const change = managerChangeOf(user, {
    kind: "transfer",
    originPropertyId: current?.property?.id,
    destinationPropertyId: property.id,
    primaryManagers: input.primaryManagers,
  });
  checkUserPropertyManagerChange(change);

  if (user.email === MOCK_INACTIVATION_UNAVAILABLE_EMAIL) throw serviceUnavailable();

  const { warnings } = applyUserPropertyManagerChange(change);
  user.officialLink = {
    property: { id: property.id, name: property.name },
    sector: { id: sector.id, name: sector.name },
    jobTitle: { id: jobTitle.id, name: jobTitle.name },
  };

  return { user: presentMasked(user, context), warnings };
}

/**
 * Destinos da transferência (`getUserTransferOptions`), no formato do contrato e
 * pelo adaptador (SPEC-019): o escopo de quem transfere, os cargos inferiores ao
 * dele (ADR-030) e o vínculo atual do usuário em `currentLink`. Usuário que não
 * existe é 404; inativo ou numa situação que não se transfere, 409, como no
 * `transferUser`.
 */
export async function getTransferOptions(userId, context = {}) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_TRANSFER);

  const user = findVisibleUser(userId);
  if (user.status === USER_STATUS.INACTIVE) {
    throw error(409, "USER_ALREADY_INACTIVE", "O usuário está inativo.");
  }
  if (!TRANSFERABLE_USER_STATUSES.includes(user.status)) throw invalidState();

  const link = user.officialLink;
  const currentLink = link?.property
    ? { property: { ...link.property }, sector: { ...link.sector }, jobTitle: { ...link.jobTitle } }
    : null;

  return toTransferOptions({ currentLink, ...contractOptions(context, true) });
}

/**
 * `reactivateUser` (ADR-056): devolve o acesso ao inativo com um vínculo novo e
 * uma senha temporária. A resposta não traz dados pessoais. Quem foi inativado
 * antes de concluir o autocadastro, e por isso não tem nome, volta com o
 * cadastro pendente.
 *
 * A chave vem antes da situação, como no servidor: repetir uma reativação
 * concluída devolve a mesma resposta, embora o usuário já não esteja inativo, e a
 * mesma chave com outro vínculo volta `IDEMPOTENCY_KEY_REUSED`. O campo recusado
 * vem sem o prefixo `officialLink.`, como na resposta do serviço.
 */
export async function reactivateUser(id, input = {}, idempotencyKey, context = {}) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_REACTIVATE);

  if (!idempotencyKey) throw validationError("Idempotency-Key");
  if (!input.officialLink) throw validationError("officialLink");
  for (const field of ["propertyId", "sectorId", "jobTitleId"]) {
    if (!input.officialLink[field]) throw validationError(field);
  }

  const user = findVisibleUser(id);
  const { propertyId, sectorId, jobTitleId } = input.officialLink;
  const link = [propertyId, sectorId, jobTitleId].join("|");
  const previous = reactivations.get(user.id);

  if (previous?.key === idempotencyKey) {
    if (previous.link !== link) {
      throw error(409, "IDEMPOTENCY_KEY_REUSED", "Esta chave já foi usada com outros dados.");
    }
    if (previous.response) return { ...previous.response };
  }
  if (user.status !== USER_STATUS.INACTIVE) throw invalidState();

  const { property, sector, jobTitle } = findLinkInStructure(input.officialLink);
  if (!property) throw validationError("propertyId");
  if (!sector) throw validationError("sectorId");
  if (!jobTitle) throw validationError("jobTitleId");
  if (jobTitle.id === MOCK_JOB_TITLE_WITHOUT_ROLES_ID) {
    throw error(409, "JOB_TITLE_WITHOUT_ROLES", "O cargo escolhido ainda não tem perfil.");
  }

  reactivations.set(user.id, { key: idempotencyKey, link });
  if (user.email === MOCK_REACTIVATION_UNAVAILABLE_EMAIL && !previous) throw serviceUnavailable();

  user.status = user.name ? USER_STATUS.ACTIVE : USER_STATUS.REGISTRATION_PENDING;
  user.officialLink = {
    property: { id: property.id, name: property.name },
    sector: { id: sector.id, name: sector.name },
    jobTitle: { id: jobTitle.id, name: jobTitle.name },
  };
  delete user.inactivationReason;
  temporaryPasswordUserIds.add(user.id);

  const response = {
    id: user.id,
    ...(user.name ? { name: user.name } : {}),
    status: user.status,
    officialLink: user.officialLink,
    reactivatedAt: new Date().toISOString(),
  };
  reactivations.set(user.id, { key: idempotencyKey, link, response });

  return { ...response };
}

/**
 * Vínculos da reativação, com a fonte de `getUserFilterOptions`: a estrutura
 * inteira, porque `users.users.reactivate` não tem escopo (SPEC-016, research D10).
 */
export async function getReactivationOptions(context = {}) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_REACTIVATE);

  return { properties: toFilterOptions(contractOptions({}, false)).tree };
}

/**
 * Opções do convite (`getInvitationOptions`), no formato do contrato e pelo
 * adaptador (SPEC-019): o que o escopo trava vem em `scope`, e só os cargos
 * inferiores ao de quem convida (ADR-030).
 */
export async function getInvitationOptions(context = {}) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_INVITATIONS_CREATE);

  return toInvitationOptions(contractOptions(context, true));
}

/**
 * Opções do filtro da lista (`getUserFilterOptions`), no formato do contrato e
 * pelo adaptador (SPEC-019): todos os cargos dos setores no escopo. Sem
 * `context`, como nas telas atuais, nada é cortado.
 */
export async function getUserFilterOptions(context = {}) {
  await mockLatency();

  return toFilterOptions(contractOptions(context, false));
}

const byStructureName = (a, b) => collator.compare(a.name, b.name);

/** Cargos com `ancestorId` na cadeia de superiores, sem o próprio. */
function descendantJobTitleIds(ancestorId) {
  const found = new Set();
  for (const id of Object.keys(MOCK_JOB_TITLE_PARENT_IDS)) {
    const visited = new Set([id]);
    let current = MOCK_JOB_TITLE_PARENT_IDS[id];
    while (current && !visited.has(current)) {
      if (current === ancestorId) {
        found.add(id);
        break;
      }
      visited.add(current);
      current = MOCK_JOB_TITLE_PARENT_IDS[current];
    }
  }

  return found;
}

/**
 * `StructureOptions` do contrato: a estrutura ativa cortada pelo escopo da
 * conta e, com `restrictJobTitles`, pelos cargos inferiores ao dela. Ramos sem
 * opção no alcance ficam com a lista vazia; tudo em ordem alfabética.
 */
function contractOptions(context, restrictJobTitles) {
  const scope = MOCK_INVITATION_SCOPES[context?.userId] ?? {};
  const restricted = Boolean(scope.propertyId);
  const allowed =
    restricted && restrictJobTitles
      ? descendantJobTitleIds(MOCK_SCOPE_JOB_TITLE_IDS[context?.userId])
      : null;

  return {
    fixed: { propertyId: scope.propertyId ?? null, sectorId: scope.sectorId ?? null },
    properties: MOCK_STRUCTURE.filter(
      (property) => !scope.propertyId || property.id === scope.propertyId,
    )
      .map((property) => ({
        id: property.id,
        name: property.name,
        sectors: property.sectors
          .filter((sector) => !scope.sectorId || sector.id === scope.sectorId)
          .map((sector) => ({
            id: sector.id,
            name: sector.name,
            jobTitles: sector.jobTitles
              .filter((jobTitle) => !allowed || allowed.has(jobTitle.id))
              .map(({ id, name }) => ({ id, name }))
              .sort(byStructureName),
          }))
          .sort(byStructureName),
      }))
      .sort(byStructureName),
  };
}

const LINK_FIELDS = Object.freeze(["propertyId", "sectorId", "jobTitleId"]);

/** `OfficialLink` com os três identificadores preenchidos, e só eles. */
function isCompleteLink(link) {
  return (
    Object.keys(link ?? {}).every((field) => LINK_FIELDS.includes(field)) &&
    LINK_FIELDS.every((field) => typeof link?.[field] === "string" && link[field].trim())
  );
}

/** Se o vínculo do usuário é o dos três identificadores informados. */
function isSameLink(officialLink, { propertyId, sectorId, jobTitleId }) {
  return (
    officialLink?.property?.id === propertyId &&
    officialLink?.sector?.id === sectorId &&
    officialLink?.jobTitle?.id === jobTitleId
  );
}

function findLinkInStructure({ propertyId, sectorId, jobTitleId } = {}) {
  const property = MOCK_STRUCTURE.find((item) => item.id === propertyId);
  const sector = property?.sectors.find((item) => item.id === sectorId);
  const jobTitle = sector?.jobTitles.find((item) => item.id === jobTitleId);

  return { property, sector, jobTitle };
}

function validateInvitation(input) {
  const email = normalizeEmail(input.email);
  if (!EMAIL_PATTERN.test(email)) throw validationError("email");

  const link = input.officialLink ?? {};
  if (!link.propertyId) throw validationError("propertyId");
  if (!link.sectorId) throw validationError("sectorId");
  if (!link.jobTitleId) throw validationError("jobTitleId");

  const { property, sector, jobTitle } = findLinkInStructure(link);
  if (!property) throw validationError("propertyId");
  if (!sector) throw validationError("sectorId");
  if (!jobTitle) throw validationError("jobTitleId");

  const admissionDate = String(input.admissionDate ?? "");
  if (
    !ISO_DATE_PATTERN.test(admissionDate) ||
    admissionDate < MIN_ADMISSION_DATE ||
    admissionDate > todayIsoDate()
  ) {
    throw validationError("admissionDate");
  }

  return { email, property, sector, jobTitle, admissionDate };
}

function emailConflict(existing) {
  if (isPendingInvitation(existing.status)) {
    return error(
      409,
      "USER_INVITATION_ALREADY_PENDING",
      "Já existe um convite pendente para este e-mail.",
    );
  }

  if (existing.status === USER_STATUS.INACTIVE) {
    return error(
      409,
      "USER_EMAIL_BELONGS_TO_INACTIVE_USER",
      "Este e-mail pertence a um usuário inativo.",
    );
  }

  return error(409, "USER_EMAIL_ALREADY_IN_USE", "Este e-mail já está em uso.");
}

/** Envio agora e o prazo de validade do convite. */
function invitationWindow() {
  const sentAt = new Date();

  return {
    sentAt: sentAt.toISOString(),
    expiresAt: new Date(sentAt.getTime() + INVITATION_VALIDITY_MS).toISOString(),
  };
}

/**
 * `inviteUser`: registra o convidado na situação `invited`. Validação de
 * campo primeiro, depois o escopo, depois o e-mail em uso — a mesma ordem em
 * que a tela consegue corrigir cada coisa.
 */
export async function inviteUser(input = {}, context = {}) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_INVITATIONS_CREATE);

  const { email, property, sector, jobTitle, admissionDate } = validateInvitation(input);

  const scope = MOCK_INVITATION_SCOPES[context?.userId] ?? {};
  if (
    (scope.propertyId && scope.propertyId !== property.id) ||
    (scope.sectorId && scope.sectorId !== sector.id)
  ) {
    throw forbidden(PERMISSIONS.USERS_INVITATIONS_CREATE);
  }

  const existing = users.find((user) => user.email === email);
  if (existing && existing.status !== USER_STATUS.INVITATION_CANCELLED) {
    throw emailConflict(existing);
  }

  // O cargo escolhido ainda não tem perfil: o convidado não conseguiria
  // autenticar (ADR-030). O mock de convite não guarda os perfis do cargo, então
  // o caso é simulado pelo cargo "Sem perfil" ou pelo prefixo do e-mail.
  if (
    jobTitle.id === MOCK_JOB_TITLE_WITHOUT_ROLES_ID ||
    email.startsWith(MOCK_JOB_TITLE_WITHOUT_ROLES_PREFIX)
  ) {
    throw error(
      409,
      "JOB_TITLE_WITHOUT_ROLES",
      "O cargo escolhido ainda não tem perfil e não pode receber convites.",
    );
  }

  // A Auth API ou o envio do e-mail falham na primeira tentativa. A repetição
  // é segura: nada foi gravado.
  if (email.startsWith(MOCK_INVITE_FAILURE_PREFIX) && !failedInviteEmails.has(email)) {
    failedInviteEmails.add(email);
    throw serviceUnavailable();
  }

  const officialLink = {
    property: { id: property.id, name: property.name },
    sector: { id: sector.id, name: sector.name },
    jobTitle: { id: jobTitle.id, name: jobTitle.name },
  };
  const invitation = { invitedBy: inviterFor(context?.userId), ...invitationWindow() };

  // O e-mail de um convite cancelado volta a `invited` no mesmo registro.
  if (existing) {
    Object.assign(existing, {
      status: USER_STATUS.INVITED,
      officialLink,
      admissionDate,
      invitation,
    });

    return present(existing, context);
  }

  const created = {
    id: `user-invited-${Date.now()}-${users.length + 1}`,
    email,
    status: USER_STATUS.INVITED,
    admissionDate,
    officialLink,
    invitation,
    documentFileIds: [],
    createdAt: invitation.sentAt,
  };
  users = [...users, created];

  return present(created, context);
}

function invitedBy(user, context) {
  return user.invitation?.invitedBy?.id === context?.userId;
}

/**
 * `listInvitations`: convites pendentes enviados por quem pergunta, do mais
 * recente para o mais antigo.
 */
export async function listInvitations(
  { page = 1, pageSize = INVITATIONS_PAGE_SIZE, status } = {},
  context = {},
) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_INVITATIONS_CREATE);

  if (status && !PENDING_INVITATION_STATUSES.includes(status)) {
    throw validationError("status");
  }

  const matches = users
    .filter((user) => isPendingInvitation(user.status) && invitedBy(user, context))
    .filter((user) => !status || user.status === status)
    .sort((a, b) => b.invitation.sentAt.localeCompare(a.invitation.sentAt));

  const result = paginate(matches, page, pageSize);

  return { ...result, items: result.items.map((user) => present(user, context)) };
}

/**
 * O que reenviar e cancelar verificam antes de agir: permissão, convite do
 * próprio remetente (FEAT-USER-012), ainda pendente, e a falha simulada do
 * cenário.
 */
async function pendingInvitationFor(id, context, failureEmail) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.USERS_INVITATIONS_CREATE);

  const user = findVisibleUser(id);
  if (!invitedBy(user, context)) throw forbidden(PERMISSIONS.USERS_INVITATIONS_CREATE);

  // O convidado do cenário `ja.aceito` troca a senha no meio da operação.
  if (user.email === MOCK_ALREADY_ACCEPTED_EMAIL && isPendingInvitation(user.status)) {
    user.status = USER_STATUS.REGISTRATION_PENDING;
  }
  if (!isPendingInvitation(user.status)) throw invalidState();
  if (user.email === failureEmail) throw serviceUnavailable();

  return user;
}

/** `resendInvitation`: nova senha temporária, prazo renovado por 24 horas. */
export async function resendInvitation(id, context = {}) {
  const user = await pendingInvitationFor(id, context, MOCK_RESEND_FAILURE_EMAIL);

  user.status = USER_STATUS.INVITED;
  user.invitation = { ...user.invitation, ...invitationWindow() };

  return present(user, context);
}

/** `cancelInvitation`: revoga a senha temporária; o convite sai da lista. */
export async function cancelInvitation(id, context = {}) {
  const user = await pendingInvitationFor(id, context, MOCK_CANCEL_FAILURE_EMAIL);

  user.status = USER_STATUS.INVITATION_CANCELLED;

  return present(user, context);
}

// ——— Perfil próprio e autocadastro (FEAT-USER-013) ———
//
// O contexto aqui é `{ userId, email }` da sessão: no backend o usuário sai do
// token. Contas de teste que não estão nas fixtures de usuários (admin, gestor
// etc.) são tratadas como ativas.

/** Usuário da sessão. `null` quando a conta não está nas fixtures. */
function findSelf(context) {
  const email = normalizeEmail(context?.email);

  return (
    users.find((user) => user.id === context?.userId) ??
    users.find((user) => email && user.email === email) ??
    null
  );
}

/** Situação da foto (`photoStatus`, SPEC-017, data-model seção 2). */
function photoStatusOf(photoFileId) {
  if (rejectedPhotoIds.has(photoFileId) || lateRejectedPhotoIds.has(photoFileId)) {
    return "rejected";
  }
  return verifyingPhotoIds.has(photoFileId) ? "verifying" : "approved";
}

/**
 * Cópia completa, como o próprio usuário a vê em `getMyProfile`, com o
 * `photoStatus` quando há foto.
 */
function selfView(user) {
  const view = present(user, { roles: ["admin"] });
  if (!user.photoFileId) return view;
  return { ...view, photoStatus: photoStatusOf(user.photoFileId) };
}

/**
 * Situação e identificador do usuário, pelo e-mail ou pelo id, para o mock de
 * autenticação, e se ele foi reativado e ainda não trocou a senha temporária
 * (`hasTemporaryPassword`). Não faz parte do contrato: a Auth API consulta o Serviço de
 * Usuários por `findUserIdentityByEmail` e `getUserIdentity`, que o app não
 * chama.
 */
export function findUserForLogin({ email, id } = {}) {
  const normalizedEmail = normalizeEmail(email);
  const user = users.find((item) =>
    id ? item.id === id : Boolean(normalizedEmail) && item.email === normalizedEmail,
  );

  return user
    ? {
        id: user.id,
        email: user.email,
        status: user.status,
        hasTemporaryPassword: temporaryPasswordUserIds.has(user.id),
      }
    : null;
}

/** A senha temporária do reativado foi trocada. Só para o mock de autenticação. */
export function clearTemporaryPassword(id) {
  temporaryPasswordUserIds.delete(id);
}

/**
 * `getMyProfile`. A primeira consulta de um convidado, que só é possível
 * depois da troca da senha temporária, o passa a `registration_pending`
 * (ADR-026).
 */
export async function getMyProfile(context = {}) {
  await mockLatency();

  const user = findSelf(context);
  if (!user) {
    const name = mockAccountNameOf(context?.userId);
    return {
      id: context?.userId,
      ...(name ? { name } : {}),
      email: normalizeEmail(context?.email),
      status: USER_STATUS.ACTIVE,
      documentFileIds: [],
      createdAt: new Date().toISOString(),
    };
  }

  if (user.status === USER_STATUS.INVITED) user.status = USER_STATUS.REGISTRATION_PENDING;

  return selfView(user);
}

/**
 * `lookupAddressByPostalCode`. CEP fora de `MOCK_ADDRESSES` responde
 * `ADDRESS_NOT_FOUND`, que também cobre o ViaCEP indisponível (ADR-027);
 * `99999-503` responde 503, como o próprio serviço fora do ar.
 */
export async function lookupAddressByPostalCode(postalCode) {
  await mockLatency();

  // A consulta mantém o padrão do ADR-027, sem a máscara ampla da SPEC-021.
  if (!LOOKUP_POSTAL_CODE_PATTERN.test(String(postalCode ?? "").trim())) {
    throw validationError("postalCode");
  }

  const digits = onlyDigits(postalCode);
  if (digits === MOCK_UNAVAILABLE_POSTAL_CODE) throw serviceUnavailable();
  const address = MOCK_ADDRESSES[digits];
  if (!address) {
    throw error(
      404,
      "ADDRESS_NOT_FOUND",
      "Não encontramos o endereço deste CEP. Preencha os dados manualmente.",
    );
  }

  return { postalCode: digits, ...address };
}

const PHOTO_MAX_BYTES = 10 * 1024 * 1024;

// Fotos reprovadas na verificação simulada: o cadastro que as cita é recusado.
const rejectedPhotoIds = new Set();
// Fotos aceitas no autocadastro e reprovadas depois dele: o perfil passa a
// trazer `photoStatus: rejected`, que abre o aviso do USR 17.21 (SPEC-017, US6).
const lateRejectedPhotoIds = new Set();
// Fotos que não saem da verificação: o perfil traz `photoStatus: verifying`.
const verifyingPhotoIds = new Set();
// Nomes de arquivo cujo envio já falhou uma vez nesta execução.
const failedPhotoUploads = new Set();

/**
 * Envio da foto de perfil. **Não é do contrato de Usuários:** no backend a
 * foto vai ao Serviço de Arquivos (ADR-015) e passa pela verificação do
 * ADR-023, assíncrona. O mock devolve a referência e o resultado inicial da
 * verificação: `rejected` quando o nome do arquivo contém "recusad", e
 * `pending` nos demais casos.
 */
export async function uploadProfilePhoto(file = {}) {
  await mockLatency();

  if (!file.uri) throw validationError("file");
  if (file.fileSize && file.fileSize > PHOTO_MAX_BYTES) throw validationError("file");
  // Tipo fora do ADR-015, como a fachada real recusa antes do `createFile`.
  if (file.mimeType && !isAcceptedImageContentType(file.mimeType)) {
    throw validationError("contentType");
  }

  const fileName = String(file.fileName ?? "");
  // Falha na primeira tentativa de cada nome, como a falta de conexão (USR 17.24).
  if (MOCK_FILE_UPLOAD_FAILURE_PATTERN.test(fileName) && !failedPhotoUploads.has(fileName)) {
    failedPhotoUploads.add(fileName);
    throw serviceUnavailable();
  }

  const rejected = MOCK_FILE_REJECTED_PATTERN.test(fileName);
  const fileId = `file-photo-${Date.now()}`;
  if (rejected) rejectedPhotoIds.add(fileId);
  if (MOCK_PROFILE_PHOTO_LATE_REJECTED_PATTERN.test(fileName)) lateRejectedPhotoIds.add(fileId);
  if (MOCK_PROFILE_PHOTO_VERIFYING_PATTERN.test(fileName)) verifyingPhotoIds.add(fileId);

  return {
    fileId,
    verification: rejected ? "rejected" : "pending",
  };
}

const REQUIRED_ADDRESS_FIELDS = Object.freeze(["street", "district", "city"]);

/**
 * Como o servidor (SPEC-017, D3): `details.fields` traz todos os campos
 * recusados, na ordem do corpo; `details.field` e `details.reason` se referem
 * ao primeiro.
 */
function validateRegistration(input) {
  const refused = [];
  const refuse = (field, reason) => refused.push({ field, reason });

  if (!String(input.firstName ?? "").trim()) refuse("firstName");
  if (!String(input.lastName ?? "").trim()) refuse("lastName");
  if (!/^\d{11}$/.test(String(input.cpf ?? "")) || !isValidCpf(input.cpf)) refuse("cpf");
  const phone = normalizePhone(input.phone);
  if (!phone.ok) refuse("phone", phone.reason);

  const address = input.address ?? {};
  const postalCode = normalizePostalCode(address.postalCode);
  if (!postalCode.ok) refuse("address.postalCode", postalCode.reason);
  for (const field of REQUIRED_ADDRESS_FIELDS) {
    if (!String(address[field] ?? "").trim()) refuse(`address.${field}`);
  }
  if (!/^[A-Z]{2}$/.test(String(address.state ?? ""))) refuse("address.state");

  if (refused.length === 0) return;

  const [first] = refused;
  throw error(400, "VALIDATION_ERROR", "Um ou mais campos são inválidos.", {
    field: first.field,
    ...(first.reason ? { reason: first.reason } : {}),
    fields: refused.map((item) => item.field),
  });
}

/**
 * `updateMyProfile`, só com a foto: o mock troca o `photoFileId` (ou o remove
 * com `null`). Exige `active`, como o servidor.
 */
export async function updateMyProfile(input = {}, context = {}) {
  await mockLatency();

  const user = findSelf(context);
  if (!user || user.status !== USER_STATUS.ACTIVE) throw invalidState();

  if ("photoFileId" in input) {
    if (input.photoFileId === null) delete user.photoFileId;
    else user.photoFileId = input.photoFileId;
  }

  return selfView(user);
}

const CPF_REFUSALS_LIMIT = 5;
const CPF_REFUSALS_WINDOW_MS = 24 * 60 * 60 * 1000;

/**
 * Segundos até o fim do bloqueio por recusas de CPF em uso, ou 0 sem bloqueio:
 * 5 recusas e menos de 24 horas desde a primeira contada (ADR-057).
 */
function cpfAttemptsRetryAfter(userId, now) {
  const refusals = cpfRefusals.get(userId);
  if (!refusals || refusals.count < CPF_REFUSALS_LIMIT) return 0;

  const remainingMs = refusals.windowStartedAt + CPF_REFUSALS_WINDOW_MS - now;
  return remainingMs > 0 ? Math.ceil(remainingMs / 1000) : 0;
}

/** Conta a recusa; janela vazia ou vencida começa outra (ADR-057). */
function registerCpfRefusal(userId, now) {
  const refusals = cpfRefusals.get(userId);
  if (!refusals || now >= refusals.windowStartedAt + CPF_REFUSALS_WINDOW_MS) {
    cpfRefusals.set(userId, { count: 1, windowStartedAt: now });
  } else {
    refusals.count += 1;
  }
}

/**
 * `completeMyRegistration`: dados obrigatórios do primeiro acesso. Exige
 * `registration_pending`; concluído, o usuário passa a `active`. As
 * verificações seguem a ordem do contrato: corpo, situação, limite de recusas,
 * CPF em uso e vínculo da foto.
 */
export async function completeMyRegistration(input = {}, context = {}) {
  await mockLatency();

  validateRegistration(input);

  const user = findSelf(context);
  if (!user || user.status !== USER_STATUS.REGISTRATION_PENDING) throw invalidState();

  const now = Date.now();
  const retryAfterSeconds = cpfAttemptsRetryAfter(user.id, now);
  if (retryAfterSeconds > 0) {
    throw new ApiRequestError(
      "Muitas tentativas com CPF já cadastrado. Tente de novo mais tarde.",
      { status: 429, code: "USER_CPF_ATTEMPTS_EXCEEDED", retryAfterSeconds },
    );
  }

  const cpfOwner = users.find((item) => item.cpf === input.cpf && item.id !== user.id);
  if (cpfOwner) {
    registerCpfRefusal(user.id, now);
    throw error(409, "USER_CPF_ALREADY_IN_USE", "Este CPF já está cadastrado.");
  }

  // No servidor, o vínculo da foto reprovada falha depois das outras
  // verificações, e só ela é recusada.
  if (input.photoFileId && rejectedPhotoIds.has(input.photoFileId)) {
    throw error(400, "VALIDATION_ERROR", "Um ou mais campos são inválidos.", {
      field: "photoFileId",
      fields: ["photoFileId"],
    });
  }

  // Falha na primeira tentativa do cenário. A repetição é segura: nada foi
  // gravado.
  if (
    user.email.startsWith(MOCK_REGISTRATION_FAILURE_PREFIX) &&
    !failedRegistrationEmails.has(user.email)
  ) {
    failedRegistrationEmails.add(user.email);
    throw serviceUnavailable();
  }

  const firstName = input.firstName.trim();
  const lastName = input.lastName.trim();
  const { complement, number, ...requiredAddress } = input.address;

  Object.assign(user, {
    firstName,
    lastName,
    name: `${firstName} ${lastName}`,
    cpf: input.cpf,
    // Só com os dígitos, sem o +55, como o servidor grava (SPEC-021).
    phone: normalizePhone(input.phone).value,
    address: {
      ...requiredAddress,
      // Só com os 8 dígitos, como o servidor grava (SPEC-021).
      postalCode: normalizePostalCode(input.address.postalCode).value,
      ...(String(number ?? "").trim() ? { number: String(number).trim() } : {}),
      ...(String(complement ?? "").trim() ? { complement: String(complement).trim() } : {}),
    },
    status: USER_STATUS.ACTIVE,
  });
  if (input.photoFileId) user.photoFileId = input.photoFileId;
  delete user.invitation;

  return selfView(user);
}