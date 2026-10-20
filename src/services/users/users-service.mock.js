import { ApiRequestError } from "../http/errors";
import { mockLatency } from "../mocks/mock-latency";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import {
  INVITATION_VALIDITY_MS,
  INVITATIONS_PAGE_SIZE,
  MOCK_ALREADY_ACCEPTED_EMAIL,
  MOCK_CANCEL_FAILURE_EMAIL,
  MOCK_INACTIVATION_UNAVAILABLE_EMAIL,
  MOCK_INVITATION_SCOPES,
  MOCK_INVITE_FAILURE_PREFIX,
  MOCK_LAST_MANAGER_EMAIL,
  MOCK_RESEND_FAILURE_EMAIL,
  MOCK_STRUCTURE,
  USERS_PAGE_SIZE,
  buildInitialUsers,
  inviterFor,
} from "../mocks/fixtures/users-fixtures";
import {
  PENDING_INVITATION_STATUSES,
  USER_STATUS,
  isPendingInvitation,
} from "./user-status";

// Implementação local do Serviço de Usuários (contrato de Usuários). Guarda as
// alterações em memória: recarregar o aplicativo volta ao estado inicial.

let users = buildInitialUsers();
// E-mails cujo convite já falhou uma vez nesta execução.
const failedInviteEmails = new Set();

/** Volta ao estado inicial das fixtures. Só para os testes automatizados. */
export function resetUsersMock() {
  users = buildInitialUsers();
  failedInviteEmails.clear();
}

const MIN_ADMISSION_DATE = "2000-01-01";
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const ISO_DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

function error(status, code, message, details) {
  return new ApiRequestError(message, { status, code, details });
}

function forbidden(permission) {
  return error(403, "FORBIDDEN", "Você não tem permissão para realizar esta ação.", {
    permission,
  });
}

function validationError(field) {
  return error(400, "VALIDATION_ERROR", "Um ou mais campos são inválidos.", { field });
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

function normalizeEmail(value) {
  return String(value ?? "").trim().toLowerCase();
}

/** Data local de hoje, `AAAA-MM-DD`, como o servidor compararia. */
function todayIsoDate() {
  const now = new Date();
  const pad = (value) => String(value).padStart(2, "0");

  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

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

/**
 * Cópia do usuário como o servidor a devolveria a quem pergunta: CPF e
 * endereço de outro usuário só com `users.personalData.read`; sem ela, os
 * campos são omitidos, e os documentos vêm vazios.
 */
function present(user, context) {
  const copy = {
    ...user,
    officialLink: user.officialLink ? { ...user.officialLink } : undefined,
    address: user.address ? { ...user.address } : undefined,
    invitation: user.invitation ? { ...user.invitation } : undefined,
    documentFileIds: [...user.documentFileIds],
  };

  if (!hasPermission(context, "users.personalData.read")) {
    delete copy.cpf;
    delete copy.address;
    copy.documentFileIds = [];
  }

  for (const key of Object.keys(copy)) {
    if (copy[key] === undefined) delete copy[key];
  }

  return copy;
}

function findUser(id) {
  const normalizedId = String(id ?? "").trim();

  return users.find((user) => user.id === normalizedId);
}

function sortKeyOf(user) {
  return normalizeSearchValue(user.name ?? user.email);
}

function matchesFilters(user, filters) {
  const statuses = [].concat(filters.status ?? []).filter(Boolean);
  const createdOn = user.createdAt.slice(0, 10);

  // Sem filtro de situação, os inativos não aparecem (`RN-ORG-167`). Convites
  // cancelados também ficam de fora: não são usuários da rede.
  if (statuses.length > 0) {
    if (!statuses.includes(user.status)) return false;
  } else if (
    user.status === USER_STATUS.INACTIVE ||
    user.status === USER_STATUS.INVITATION_CANCELLED
  ) {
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
 * `listUsers`: página de usuários por nome crescente, com busca no nome e no
 * e-mail e os filtros do contrato.
 *
 * `filters.status` aceita também uma lista: o filtro "Convite pendente" da
 * tela reúne `invited` e `invitation_expired`, que o contrato filtra
 * separadamente (pendência registrada na Especificação de UX/UI — Usuários).
 */
export async function listUsers(
  { page = 1, pageSize = USERS_PAGE_SIZE, search = "", filters = {} } = {},
  context = {},
) {
  await mockLatency();
  requirePermission(context, "users.users.read");

  if (filters.createdFrom && filters.createdTo && filters.createdFrom > filters.createdTo) {
    throw validationError("createdFrom");
  }

  const normalizedSearch = normalizeSearchValue(search);
  const matches = users
    .filter((user) => matchesFilters(user, filters))
    .filter(
      (user) =>
        !normalizedSearch ||
        normalizeSearchValue(user.name).includes(normalizedSearch) ||
        normalizeSearchValue(user.email).includes(normalizedSearch),
    )
    .sort((a, b) => sortKeyOf(a).localeCompare(sortKeyOf(b), "pt-BR"))
    .map((user) => {
      // O gestor pode ser omitido na listagem.
      const { manager: _manager, ...item } = present(user, context);

      return item;
    });

  return paginate(matches, page, pageSize);
}

/** `getUser`: detalhe do usuário, inclusive inativo. */
export async function getUser(id, context = {}) {
  await mockLatency();
  requirePermission(context, "users.users.read");

  const user = findUser(id);
  if (!user || user.status === USER_STATUS.INVITATION_CANCELLED) throw userNotFound();

  return present(user, context);
}

/** Propriedades em que o usuário é o único responsável. */
function propertiesManagedOnlyBy(user) {
  if (!user.name) return [];

  return MOCK_STRUCTURE.filter((property) => property.managerName === user.name).map(
    (property) => property.id,
  );
}

/**
 * `inactivateUser`: encerra o vínculo com o motivo obrigatório. Só responde
 * sucesso depois da "revogação" das sessões (ADR-025).
 */
export async function inactivateUser(id, { reason } = {}, context = {}) {
  await mockLatency();
  requirePermission(context, "users.users.inactivate");

  const user = findUser(id);
  if (!user || user.status === USER_STATUS.INVITATION_CANCELLED) throw userNotFound();

  const trimmedReason = String(reason ?? "").trim();
  if (!trimmedReason) throw validationError("reason");

  if (user.status === USER_STATUS.INACTIVE) {
    throw error(409, "USER_ALREADY_INACTIVE", "O usuário já está inativo.");
  }

  const managedProperties = propertiesManagedOnlyBy(user);
  if (user.email === MOCK_LAST_MANAGER_EMAIL && managedProperties.length > 0) {
    throw error(
      409,
      "USER_IS_LAST_PROPERTY_MANAGER",
      "O usuário é o último responsável de uma propriedade.",
      { propertyIds: managedProperties },
    );
  }

  if (user.email === MOCK_INACTIVATION_UNAVAILABLE_EMAIL) throw serviceUnavailable();

  user.status = USER_STATUS.INACTIVE;
  user.inactivationReason = trimmedReason;
  delete user.officialLink;
  delete user.manager;

  return present(user, context);
}

/**
 * Escopo da permissão de convite e as opções do vínculo.
 *
 * **Não existe no contrato.** A Especificação de UX/UI — Usuários (seção 5.1)
 * registra como pendente a operação que informe o escopo; as opções viriam de
 * Estrutura Organizacional (`listJobTitles` com `descendantOf`). O mock junta
 * as duas coisas para o formulário funcionar até as operações existirem.
 *
 * Devolve só propriedades e setores ativos dentro do escopo, e o que o escopo
 * fixa em `scope`.
 */
export async function getInvitationOptions(context = {}) {
  await mockLatency();
  requirePermission(context, "users.invitations.create");

  const scope = MOCK_INVITATION_SCOPES[context?.userId] ?? {};
  const properties = MOCK_STRUCTURE.filter(
    (property) => !scope.propertyId || property.id === scope.propertyId,
  ).map((property) => ({
    id: property.id,
    name: property.name,
    sectors: property.sectors
      .filter((sector) => !scope.sectorId || sector.id === scope.sectorId)
      .map((sector) => ({
        id: sector.id,
        name: sector.name,
        jobTitles: sector.jobTitles.map((jobTitle) => ({ ...jobTitle })),
      })),
  }));

  return { scope: { ...scope }, properties };
}

/** Opções dos filtros da lista: propriedades, setores e cargos ativos. */
export async function getUserFilterOptions() {
  await mockLatency();

  const sectors = new Map();
  const jobTitles = new Map();

  for (const property of MOCK_STRUCTURE) {
    for (const sector of property.sectors) {
      sectors.set(sector.id, sector.name);
      for (const jobTitle of sector.jobTitles) jobTitles.set(jobTitle.id, jobTitle.name);
    }
  }

  const byName = (a, b) => a.name.localeCompare(b.name, "pt-BR");
  const toList = (map) => [...map].map(([id, name]) => ({ id, name })).sort(byName);

  return {
    properties: MOCK_STRUCTURE.map(({ id, name }) => ({ id, name })).sort(byName),
    sectors: toList(sectors),
    jobTitles: toList(jobTitles),
  };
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
  if (!link.propertyId) throw validationError("officialLink.propertyId");
  if (!link.sectorId) throw validationError("officialLink.sectorId");
  if (!link.jobTitleId) throw validationError("officialLink.jobTitleId");

  const { property, sector, jobTitle } = findLinkInStructure(link);
  if (!property) throw validationError("officialLink.propertyId");
  if (!sector) throw validationError("officialLink.sectorId");
  if (!jobTitle) throw validationError("officialLink.jobTitleId");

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

function newInvitation(context) {
  const sentAt = new Date();

  return {
    invitedBy: inviterFor(context?.userId),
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
  requirePermission(context, "users.invitations.create");

  const { email, property, sector, jobTitle, admissionDate } = validateInvitation(input);

  const scope = MOCK_INVITATION_SCOPES[context?.userId] ?? {};
  if (
    (scope.propertyId && scope.propertyId !== property.id) ||
    (scope.sectorId && scope.sectorId !== sector.id)
  ) {
    throw forbidden("users.invitations.create");
  }

  const existing = users.find((user) => user.email === email);
  if (existing && existing.status !== USER_STATUS.INVITATION_CANCELLED) {
    throw emailConflict(existing);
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
  const invitation = newInvitation(context);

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
  requirePermission(context, "users.invitations.create");

  if (status && !PENDING_INVITATION_STATUSES.includes(status)) {
    throw validationError("status");
  }

  const items = users
    .filter((user) => isPendingInvitation(user.status) && invitedBy(user, context))
    .filter((user) => !status || user.status === status)
    .sort((a, b) => b.invitation.sentAt.localeCompare(a.invitation.sentAt))
    .map((user) => present(user, context));

  return paginate(items, page, pageSize);
}

function findOwnPendingInvitation(id, context) {
  const user = findUser(id);
  if (!user || user.status === USER_STATUS.INVITATION_CANCELLED) throw userNotFound();
  // Só quem convidou reenvia ou cancela (FEAT-USER-012).
  if (!invitedBy(user, context)) throw forbidden("users.invitations.create");

  return user;
}

/** O convidado do cenário `ja.aceito` troca a senha no meio da operação. */
function acceptIfScenario(user) {
  if (user.email === MOCK_ALREADY_ACCEPTED_EMAIL && isPendingInvitation(user.status)) {
    user.status = USER_STATUS.REGISTRATION_PENDING;
  }
}

/** `resendInvitation`: nova senha temporária, prazo renovado por 24 horas. */
export async function resendInvitation(id, context = {}) {
  await mockLatency();
  requirePermission(context, "users.invitations.create");

  const user = findOwnPendingInvitation(id, context);
  acceptIfScenario(user);
  if (!isPendingInvitation(user.status)) throw invalidState();
  if (user.email === MOCK_RESEND_FAILURE_EMAIL) throw serviceUnavailable();

  const sentAt = new Date();
  user.status = USER_STATUS.INVITED;
  user.invitation = {
    ...user.invitation,
    sentAt: sentAt.toISOString(),
    expiresAt: new Date(sentAt.getTime() + INVITATION_VALIDITY_MS).toISOString(),
  };

  return present(user, context);
}

/** `cancelInvitation`: revoga a senha temporária; o convite sai da lista. */
export async function cancelInvitation(id, context = {}) {
  await mockLatency();
  requirePermission(context, "users.invitations.create");

  const user = findOwnPendingInvitation(id, context);
  acceptIfScenario(user);
  if (!isPendingInvitation(user.status)) throw invalidState();
  if (user.email === MOCK_CANCEL_FAILURE_EMAIL) throw serviceUnavailable();

  user.status = USER_STATUS.INVITATION_CANCELLED;

  return present(user, context);
}
