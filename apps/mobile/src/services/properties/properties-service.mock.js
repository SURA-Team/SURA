import { isMockUsersServiceAvailable } from "../mocks/fixtures/sectors-fixtures";
import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { PROPERTY_STATUS } from "./property-status";
import { mockLatency } from "../mocks/mock-latency";
import { assertNotBlocked, completedEffects, operationImpact } from "../mocks/operation-impact";
import { findMockUploadedFileUri } from "../files/files-service.mock";
import {
  MOCK_PHOTO_URL_SCHEME,
  MOCK_PROPERTIES,
  PROPERTIES_PAGE_SIZE,
} from "../mocks/fixtures/properties-fixtures";
import { propertyHistoryOf } from "../mocks/history-store";
import { sectorRefsOfType } from "../mocks/property-type-sectors-store";
import { MOCK_ADDRESSES } from "../mocks/fixtures/users-fixtures";
import {
  cancelPropertyPendingInvitations,
  countPropertyLinks,
  listPropertyUserLinks,
  previewPropertyLinks,
} from "../users/users-service.mock";
import {
  normalizeCnpj,
  normalizePhone,
  normalizePostalCode,
} from "../validation/brazilian-formats";
import {
  MOCK_PHOTO_DESCRIPTION_MAX_LENGTH,
  MOCK_PROPERTY_CONFLICT_NAME,
  MOCK_PROPERTY_ERROR_NAME,
  MOCK_PROPERTY_MANAGERS,
  PROPERTY_TYPE_OPTIONS,
  REGION_OPTIONS,
  STATE_OPTIONS,
  findRegionByState,
} from "../mocks/fixtures/property-form-fixtures";

// Mock de cliente (ADR-021) das operações de propriedades do contrato
// `estrutura-organizacional.openapi.yaml`. Mesmos formatos, códigos de erro e
// controle otimista por `ETag` da API real; o estado vive só em memória.
//
// Responsáveis (SPEC-013, ADR-040): a propriedade ativa tem de 1 a 5, com um
// principal, em `managers`; a resposta repete o principal em `managerId` e
// `managerName`, obsoletos, como o servidor. A escrita aceita só `managers`.

// Limite de responsáveis por propriedade (FR-011).
const PROPERTY_MANAGERS_LIMIT = 5;
// `history` do detalhe (SPEC-012): `maxItems: 5` no contrato.
const RECENT_HISTORY_LIMIT = 5;
const NO_MANAGERS = Object.freeze([]);

// Propriedades criadas e editadas na execução atual. As fixtures são congeladas
// e compartilhadas; a versão vigente de cada uma fica aqui.
const createdProperties = [];
const propertyOverrides = new Map();

// Versão de cada propriedade, para o `ETag`. Sem entrada, a versão é 1.
const versions = new Map();

/** Volta ao estado inicial das fixtures. Só para os testes automatizados. */
export function resetPropertiesMock() {
  createdProperties.length = 0;
  propertyOverrides.clear();
  versions.clear();
}

function allProperties() {
  return [...createdProperties, ...MOCK_PROPERTIES].map(
    (property) => propertyOverrides.get(property.id) ?? property,
  );
}

function versionOf(id) {
  return versions.get(id) ?? 1;
}

function etagOf(id) {
  return `"${id}-v${versionOf(id)}"`;
}

function findPropertyOrThrow(id) {
  const normalizedId = String(id ?? "").trim();
  const property = allProperties().find((item) => item.id === normalizedId);

  if (!property) {
    throw new ApiRequestError("Propriedade não encontrada.", {
      status: 404,
      code: "PROPERTY_NOT_FOUND",
    });
  }

  return property;
}

/** `FORBIDDEN` com `details.requiredPermission` (ADR-019). */
function assertPermission(context, permission) {
  if (findPermissionsByRoles(context?.roles).includes(permission)) return;

  throw new ApiRequestError("Você não tem permissão para esta ação.", {
    status: 403,
    code: "FORBIDDEN",
    details: { requiredPermission: permission },
  });
}

/**
 * `If-Match` obrigatório (428) e igual à versão atual (412), como no ADR-017.
 *
 * O nome reservado `MOCK_PROPERTY_CONFLICT_NAME` simula outra pessoa salvando
 * antes: a versão avança e o envio cai no 412.
 */
function assertCurrentVersion(property, etag, nextName) {
  if (!etag) {
    throw new ApiRequestError("Informe a versão do registro no header If-Match.", {
      status: 428,
      code: "PRECONDITION_REQUIRED",
    });
  }

  if (String(nextName ?? "").trim().toLowerCase() === MOCK_PROPERTY_CONFLICT_NAME) {
    versions.set(property.id, versionOf(property.id) + 1);
  }

  if (etag !== etagOf(property.id)) {
    throw new ApiRequestError(
      "O registro foi alterado por outra pessoa. Recarregue e tente novamente.",
      { status: 412, code: "PRECONDITION_FAILED" },
    );
  }
}

/** URL de leitura da foto, resolvida a cada resposta, como no backend. */
function photoUrlOf(photoFileId) {
  if (!photoFileId) return undefined;

  const uploadedUri = findMockUploadedFileUri(photoFileId);
  if (uploadedUri) return uploadedUri;

  return `${MOCK_PHOTO_URL_SCHEME}${photoFileId.replace(/^file-/, "")}`;
}

function managersOf(property) {
  return property?.managers ?? NO_MANAGERS;
}

/**
 * `managers` da resposta, com o principal primeiro, e o espelho obsoleto em
 * `managerId` e `managerName` (research D1). Sem responsáveis, como na
 * propriedade inativa, os três ficam de fora (RN-ORG-40).
 */
function presentManagers(property) {
  const managers = managersOf(property);
  const primary = managers.find((manager) => manager.primary);

  if (!primary) return {};

  return {
    managers: managers.map((manager) => ({ ...manager })),
    managerId: primary.id,
    ...(primary.name ? { managerName: primary.name } : {}),
  };
}

/**
 * Resposta no formato `Property`, com `photoUrl` resolvida e sem campos vazios.
 * Os setores são os vigentes do tipo, lidos a cada resposta (ADR-017).
 */
function present(property) {
  const photoUrl = photoUrlOf(property.photoFileId);
  // `teamSize` é só das fixtures, para os mocks de setores; não é do contrato.
  const { photoFileId, teamSize, managers: _managers, ...rest } = property;

  return {
    ...rest,
    ...presentManagers(property),
    // Contado dos usuários do mock, como a lista de usuários da propriedade.
    // Nulo com o Serviço de Usuários fora (SPEC-011, FR-010).
    collaboratorsCount: isMockUsersServiceAvailable()
      ? countPropertyLinks(property.id).linkedUsersCount
      : null,
    sectors: sectorRefsOfType(property.type),
    ...(photoFileId ? { photoFileId, photoUrl } : {}),
  };
}

/** Grava a versão nova. O histórico do mock não ganha item (`history-store`). */
function saveProperty(current, changes) {
  const property = Object.freeze({ ...current, ...changes });

  propertyOverrides.set(property.id, property);
  versions.set(property.id, versionOf(property.id) + 1);

  return property;
}

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

function digitsOf(value) {
  return String(value ?? "").replace(/\D/g, "");
}

// Situações aceitas em `status` (SPEC-019, FR-012): `all` traz todas.
const LIST_STATUS_VALUES = ["all", PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.INACTIVE];

/**
 * `listProperties`. Sem `status`, só as ativas (RN-ORG-167 a RN-ORG-169); `all`,
 * `active` e `inactive` escolhem a situação, e outro valor é 400 (SPEC-019). A busca ignora caixa, acento e a máscara do CNPJ. Ordena pelo
 * nome, em ordem crescente por padrão, como o contrato, ou pela data de cadastro
 * (`sortBy=createdAt`). A propriedade do mock não guarda essa data: a posição
 * invertida conta como a ordem de cadastro, porque as cadastradas na execução vêm
 * primeiro, da mais nova à mais antiga.
 */
export async function listProperties({
  page = 1,
  pageSize = PROPERTIES_PAGE_SIZE,
  search = "",
  filters = {},
  sortBy = "name",
  sortOrder = "asc",
} = {}) {
  await mockLatency();
  if (filters.status && !LIST_STATUS_VALUES.includes(filters.status)) {
    throw validationError("status");
  }

  const normalizedSearch = normalizeSearchValue(search);
  const searchDigits = digitsOf(search);
  const properties = allProperties();
  const createdRank = new Map(
    properties.map((property, index) => [property.id, properties.length - index]),
  );
  const filtered = properties.filter((property) => {
    const matchesSearch =
      !normalizedSearch ||
      normalizeSearchValue(property.name).includes(normalizedSearch) ||
      (searchDigits.length > 0 && property.document.includes(searchDigits));
    const matchesType = !filters.type || property.type === filters.type;
    const matchesRegion = !filters.region || property.region === filters.region;
    const matchesStatus =
      filters.status === "all" ||
      (filters.status
        ? property.status === filters.status
        : property.status !== PROPERTY_STATUS.INACTIVE);

    return matchesSearch && matchesType && matchesRegion && matchesStatus;
  }).sort((a, b) => {
    const order =
      sortBy === "createdAt"
        ? createdRank.get(a.id) - createdRank.get(b.id)
        : a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" });
    return sortOrder === "desc" ? -order : order;
  });
  const totalItems = filtered.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    // A listagem pode omitir `sectors`.
    items: filtered.slice(start, start + pageSize).map((property) => {
      const { sectors, ...item } = present(property);
      const collaboratorPreviews = item.collaboratorsCount
        ? previewPropertyLinks(property.id)
        : [];
      return collaboratorPreviews.length > 0 ? { ...item, collaboratorPreviews } : item;
    }),
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}

/**
 * `getProperty`, com o `ETag` da versão atual. É a única resposta com `history`,
 * os 5 itens mais recentes (SPEC-012, FR-006). O servidor o omite sem
 * `structures.history.read`; o mock não recebe os papéis aqui e sempre o devolve.
 */
export async function getProperty(id) {
  await mockLatency();

  const property = findPropertyOrThrow(id);
  const history = propertyHistoryOf(property).slice(0, RECENT_HISTORY_LIMIT);

  return { property: { ...present(property), history }, etag: etagOf(property.id) };
}

/**
 * `listPropertyLinkedUsers` (SPEC-018), sobre os usuários do mock. Pede a
 * leitura de propriedades e a de vínculos, que o Serviço de Usuários confere no
 * servidor. `pendingInvitationsCount` vem só na primeira página, sem busca.
 */
export async function listPropertyLinkedUsers(
  id,
  { page = 1, pageSize = PROPERTIES_PAGE_SIZE, search = "" } = {},
  context = {},
) {
  await mockLatency();
  assertPermission(context, PERMISSIONS.PROPERTIES_READ);
  const property = findPropertyOrThrow(id);
  assertPermission(context, PERMISSIONS.USERS_LINKS_READ);

  const links = listPropertyUserLinks(property.id, { page, pageSize, search }, context);
  if (page !== 1 || search.trim()) return links;

  return {
    ...links,
    pendingInvitationsCount: countPropertyLinks(property.id).pendingInvitationsCount,
  };
}

export async function getPropertyFormOptions() {
  await mockLatency();

  // Sem `statuses`: a situação não é escolhida no formulário (ADR-037).
  return {
    types: PROPERTY_TYPE_OPTIONS,
    states: STATE_OPTIONS,
    regions: REGION_OPTIONS,
  };
}

/**
 * `lookupPropertyAddressByPostalCode` (SPEC-005, D6). Os mesmos endereços do
 * mock do autocadastro; CEP fora deles responde `ADDRESS_NOT_FOUND`, que também
 * cobre o ViaCEP indisponível (ADR-027). CEP fora do formato da SPEC-021 é
 * `VALIDATION_ERROR` em `postalCode`, sem consulta.
 */
export async function lookupPropertyAddress(postalCode) {
  await mockLatency();

  const normalized = normalizePostalCode(postalCode);
  if (!normalized.ok) throw validationError("postalCode", normalized.reason);

  const address = MOCK_ADDRESSES[normalized.value];
  if (!address) {
    throw new ApiRequestError(
      "Não encontramos o endereço deste CEP. Preencha os dados manualmente.",
      { status: 404, code: "ADDRESS_NOT_FOUND" },
    );
  }

  return {
    postalCode: normalized.value,
    street: address.street,
    district: address.district,
    city: address.city,
    stateCode: address.state,
  };
}

export const MANAGER_SEARCH_DEFAULT_LIMIT = 8;

/** `listPropertyManagers`: query vazia devolve o início da lista. */
export async function listPropertyManagers({
  query = "",
  limit = MANAGER_SEARCH_DEFAULT_LIMIT,
} = {}) {
  await mockLatency();

  const normalizedQuery = normalizeSearchValue(query);
  const safeLimit = Math.max(0, Math.trunc(limit));
  const matches = normalizedQuery
    ? MOCK_PROPERTY_MANAGERS.filter((manager) =>
        normalizeSearchValue(manager.name).includes(normalizedQuery),
      )
    : MOCK_PROPERTY_MANAGERS;

  return {
    items: matches.slice(0, safeLimit).map((manager) => ({ ...manager })),
  };
}

/** `details.reason` só nos campos da SPEC-021 (CNPJ, CEP e telefone). */
function validationError(field, reason) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: reason ? { field, reason } : { field },
  });
}

// Sem `status`: como no servidor, a situação enviada é campo desconhecido e
// recusada com `VALIDATION_ERROR` (ADR-037).
const CREATE_FIELDS = [
  "name",
  "document",
  "type",
  "zipCode",
  "stateCode",
  "city",
  "addressLine",
  "managers",
  "phone",
  "email",
  "notes",
  "photoFileId",
  "photoDescription",
];
const UPDATE_FIELDS = CREATE_FIELDS.filter((field) => field !== "type");
const MANAGER_INPUT_FIELDS = Object.freeze(["id", "primary"]);
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/**
 * `managers` de `PropertyInput`, `PropertyUpdateInput` e `PropertyActivateInput`
 * (SPEC-013, research D3), com as recusas nesta ordem, todas 400 sem o valor:
 * lista ausente ou vazia e mais de 5 em `managers`; `id` repetido em
 * `managers[<posição>].id`; dois ou mais itens sem exatamente um principal em
 * `managers`; quem não é candidato em `managers[<posição>].id`.
 *
 * Só os novos são conferidos como candidatos: quem já está em
 * `currentManagers` continua sem nova conferência. Com um único item, ele é o
 * principal (RN-ORG-35). Devolve a lista gravada, com o principal primeiro.
 */
function readManagersInput(managers, { currentManagers = NO_MANAGERS } = {}) {
  if (!Array.isArray(managers) || managers.length === 0) throw validationError("managers");
  if (managers.length > PROPERTY_MANAGERS_LIMIT) throw validationError("managers");

  const ids = managers.map((item, position) => {
    if (!item || typeof item !== "object") throw validationError(`managers[${position}].id`);

    const unknownField = Object.keys(item).find(
      (field) => !MANAGER_INPUT_FIELDS.includes(field),
    );
    if (unknownField) throw validationError(`managers[${position}].${unknownField}`);

    return typeof item.id === "string" ? item.id.trim() : "";
  });
  ids.forEach((id, position) => {
    if (!id || ids.indexOf(id) !== position) throw validationError(`managers[${position}].id`);
  });

  const primaries = managers.filter((item) => item.primary === true).length;
  if (managers.length > 1 && primaries !== 1) throw validationError("managers");

  const resolved = ids.map((id, position) => {
    const person =
      currentManagers.find((manager) => manager.id === id) ??
      MOCK_PROPERTY_MANAGERS.find((manager) => manager.id === id);
    if (!person) throw validationError(`managers[${position}].id`);

    return Object.freeze({
      id,
      name: person.name,
      primary: managers.length === 1 || managers[position].primary === true,
      // Cargo e propriedade do vínculo (research D10).
      ...(person.jobTitleName ? { jobTitleName: person.jobTitleName } : {}),
      ...(person.linkPropertyName ? { linkPropertyName: person.linkPropertyName } : {}),
    });
  });

  return Object.freeze([
    ...resolved.filter((manager) => manager.primary),
    ...resolved.filter((manager) => !manager.primary),
  ]);
}

/** Na propriedade inativa, `managers` com itens é recusado (RN-ORG-21). */
function readInactiveManagersInput(managers) {
  if (Array.isArray(managers) && managers.length === 0) return NO_MANAGERS;
  if (managers !== undefined) throw validationError("managers");

  return NO_MANAGERS;
}

/**
 * Validação de `PropertyInput` e `PropertyUpdateInput`, com as recusas do
 * ADR-011: campo desconhecido, ausente ou inválido vira `VALIDATION_ERROR` com
 * `details.field`, sem ecoar o valor. `readManagers` lê `managers` na posição
 * em que o responsável era conferido.
 */
function readPropertyInput(input = {}, { allowedFields, readManagers }) {
  const unknownField = Object.keys(input).find(
    (field) => !allowedFields.includes(field),
  );
  if (unknownField) throw validationError(unknownField);

  const text = (field) => String(input[field] ?? "").trim();
  const values = Object.fromEntries(
    allowedFields
      .filter((field) => field !== "managers")
      .map((field) => [field, text(field)]),
  );

  // RN-ORG-198: obrigatórios; telefone, e-mail, observações e foto opcionais.
  if (!values.name) throw validationError("name");
  // CNPJ com máscara e letras minúsculas aceito e gravado na forma do
  // servidor; dígito verificador conferido (SPEC-021).
  const document = normalizeCnpj(values.document);
  if (!document.ok) throw validationError("document", document.reason);
  values.document = document.value;
  if (
    allowedFields.includes("type") &&
    !PROPERTY_TYPE_OPTIONS.some((option) => option.value === values.type)
  ) {
    throw validationError("type");
  }
  // CEP com ou sem máscara, gravado com os 8 dígitos (SPEC-021).
  const zipCode = normalizePostalCode(values.zipCode);
  if (!zipCode.ok) throw validationError("zipCode", zipCode.reason);
  values.zipCode = zipCode.value;
  if (!findRegionByState(values.stateCode)) throw validationError("stateCode");
  if (!values.city) throw validationError("city");
  if (!values.addressLine) throw validationError("addressLine");
  values.managers = readManagers(input.managers);
  // Telefone opcional; quando informado, gravado só com os dígitos (SPEC-021).
  if (values.phone) {
    const phone = normalizePhone(values.phone);
    if (!phone.ok) throw validationError("phone", phone.reason);
    values.phone = phone.value;
  }
  if (values.email && !EMAIL_PATTERN.test(values.email)) {
    throw validationError("email");
  }
  if (values.photoDescription.length > MOCK_PHOTO_DESCRIPTION_MAX_LENGTH) {
    throw validationError("photoDescription");
  }

  return values;
}

function stateNameOf(stateCode) {
  return (
    STATE_OPTIONS.find((option) => option.value === stateCode)?.label.replace(
      /^.. — /,
      "",
    ) ?? stateCode
  );
}

/** Campos gravados a partir da entrada; os opcionais vazios ficam de fora. */
function toPropertyRecord(values) {
  const optional = (field) => (values[field] ? { [field]: values[field] } : {});

  return {
    name: values.name,
    document: values.document,
    region: findRegionByState(values.stateCode),
    city: values.city,
    state: stateNameOf(values.stateCode),
    stateCode: values.stateCode.toUpperCase(),
    zipCode: values.zipCode,
    addressLine: values.addressLine,
    managers: values.managers,
    phone: values.phone || undefined,
    email: values.email || undefined,
    notes: values.notes || undefined,
    photoFileId: values.photoFileId || undefined,
    ...optional("photoDescription"),
  };
}

function assertNotTheErrorScenario(name) {
  if (name.toLowerCase() === MOCK_PROPERTY_ERROR_NAME) {
    throw new ApiRequestError("Erro interno do servidor.", {
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  }
}

function assertDocumentIsAvailable(document, ignoredId = null) {
  const isDuplicated = allProperties().some(
    (property) => property.id !== ignoredId && property.document === document,
  );

  if (isDuplicated) {
    throw new ApiRequestError("Este CNPJ já está cadastrado em outra propriedade.", {
      status: 409,
      code: "PROPERTY_ALREADY_EXISTS",
    });
  }
}

/**
 * `createProperty`. Nasce sempre `active` (ADR-037); o código interno é gerado
 * aqui (RN-ORG-02).
 *
 * `context.roles` existe só no mock, que não tem sessão: o servidor real deriva
 * as permissões do access token.
 */
export async function createProperty(input = {}, context = {}) {
  await mockLatency();

  assertPermission(context, PERMISSIONS.PROPERTIES_CREATE);

  const values = readPropertyInput(input, {
    allowedFields: CREATE_FIELDS,
    readManagers: (managers) => readManagersInput(managers),
  });

  assertNotTheErrorScenario(values.name);
  assertDocumentIsAvailable(values.document);

  const sequence = MOCK_PROPERTIES.length + createdProperties.length + 1;
  const property = Object.freeze({
    id: `property-nova-${createdProperties.length + 1}`,
    code: `PRO-${String(sequence).padStart(4, "0")}`,
    type: values.type,
    status: PROPERTY_STATUS.ACTIVE,
    ...toPropertyRecord(values),
    jobTitlesCount: 0,
    // A propriedade nasce com os setores do seu tipo (ADR-017); `present` os lê
    // do estado vigente.
  });

  createdProperties.unshift(property);

  return present(property);
}

/**
 * `updateProperty`. `type` é imutável e recusado com 400 (ADR-017); a
 * situação não muda pela edição e `status` é recusado (ADR-037); setores e
 * colaboradores não mudam; exige `If-Match`.
 *
 * `managers` é a lista final de responsáveis (SPEC-013): obrigatória na
 * propriedade ativa, só os novos são conferidos, e a troca muda a versão. Na
 * propriedade inativa, a lista com itens é recusada (RN-ORG-21).
 */
export async function updateProperty(id, input = {}, { etag, roles } = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.PROPERTIES_UPDATE);

  const values = readPropertyInput(input, {
    allowedFields: UPDATE_FIELDS,
    readManagers: (managers) =>
      current.status === PROPERTY_STATUS.INACTIVE
        ? readInactiveManagersInput(managers)
        : readManagersInput(managers, { currentManagers: managersOf(current) }),
  });

  assertCurrentVersion(current, etag, values.name);
  assertNotTheErrorScenario(values.name);
  assertDocumentIsAvailable(values.document, current.id);

  const property = saveProperty(current, toPropertyRecord(values));

  return { property: present(property), etag: etagOf(property.id) };
}

function assertPropertyNotInactive(property) {
  if (property.status !== PROPERTY_STATUS.INACTIVE) return;

  throw new ApiRequestError("Esta propriedade já está inativa.", {
    status: 409,
    code: "PROPERTY_ALREADY_INACTIVE",
  });
}

/**
 * O que impede a inativação e o que ela cancelaria, para a recusa e para a
 * consulta prévia (SPEC-010, D6). Só os usuários com vínculo ativo bloqueiam
 * (RN-ORG-13); os convites pendentes vão à parte, em `details.effects`
 * (ADR-052; SPEC-005, D9). As duas contagens vêm dos usuários do mock, como
 * "Ver colaboradores".
 */
function assessInactivation(property) {
  const { linkedUsersCount, pendingInvitationsCount } = countPropertyLinks(property.id);

  return operationImpact({
    blocked: linkedUsersCount > 0,
    code: "PROPERTY_HAS_LINKED_USERS",
    details: { linkedUsersCount, effects: { pendingInvitationsCount } },
  });
}

/** `getPropertyInactivationImpact`: só leitura, com a permissão da ação (FR-017). */
export async function getPropertyInactivationImpact(id, { roles } = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.PROPERTIES_UPDATE);
  assertPropertyNotInactive(current);

  return assessInactivation(current);
}

/**
 * `inactivateProperty`. Bloqueada só por usuários com vínculo ativo
 * (RN-ORG-13). Concluída, cancela os convites pendentes da propriedade e
 * devolve a quantidade em `effects` (ADR-052; SPEC-010, D19).
 */
export async function inactivateProperty(id, { etag, roles } = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.PROPERTIES_UPDATE);
  assertCurrentVersion(current, etag);

  assertPropertyNotInactive(current);
  assertNotBlocked(
    assessInactivation(current),
    "A propriedade possui usuários com vínculo ativo.",
  );

  const cancelledInvitationsCount = cancelPropertyPendingInvitations(current.id);

  // A inativação encerra todos os responsáveis (RN-ORG-21 e RN-ORG-40).
  const property = saveProperty(current, {
    status: PROPERTY_STATUS.INACTIVE,
    managers: NO_MANAGERS,
  });

  return {
    property: present(property),
    etag: etagOf(property.id),
    effects: completedEffects(cancelledInvitationsCount),
  };
}

/**
 * `activateProperty`: reativa a propriedade inativa, sempre como `active`, com
 * os responsáveis escolhidos (RN-ORG-10, RN-ORG-31 e SPEC-013), nas regras de
 * `managers` do cadastro. Os vínculos anteriores não voltam (RN-ORG-27 e
 * RN-ORG-40). Propriedade ativa é 409 `PROPERTY_NOT_INACTIVE`.
 */
export async function activateProperty(id, { managers } = {}, { etag, roles } = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.PROPERTIES_UPDATE);
  // A lista ausente ou vazia é erro do corpo, recusado antes das regras de
  // estado.
  if (!Array.isArray(managers) || managers.length === 0) throw validationError("managers");
  assertCurrentVersion(current, etag);

  if (current.status !== PROPERTY_STATUS.INACTIVE) {
    throw new ApiRequestError("A propriedade não está inativa.", {
      status: 409,
      code: "PROPERTY_NOT_INACTIVE",
    });
  }

  const property = saveProperty(current, {
    status: PROPERTY_STATUS.ACTIVE,
    managers: readManagersInput(managers),
  });

  return { property: present(property), etag: etagOf(property.id) };
}

function managerChangeError(code, message, details) {
  return new ApiRequestError(message, { status: 409, code, details });
}

/**
 * Efeito de uma inativação ou transferência de usuário sobre os responsáveis da
 * propriedade (SPEC-013, research D6), sem gravar nada. `userId` é o
 * identificador do usuário como responsável, como em
 * `UserPropertyManagerChangeInput`.
 *
 * - inativação: encerra a responsabilidade em todas as propriedades;
 * - transferência para outra propriedade: encerra na origem e acrescenta como
 *   adicional no destino, se ele respondia pela origem (FR-012 e FR-014);
 * - transferência na mesma propriedade: nada muda.
 *
 * Bloqueios, nesta ordem: o único responsável (`USER_IS_LAST_PROPERTY_MANAGER`),
 * `primaryManagers` inválido (400) e o principal sem o novo principal
 * (`USER_IS_PRIMARY_PROPERTY_MANAGER`). Destino com 5 responsáveis não bloqueia:
 * vira aviso.
 */
function planUserManagerChange({
  userId,
  kind,
  originPropertyId,
  destinationPropertyId,
  primaryManagers = [],
}) {
  const properties = allProperties();
  const isManagerOf = (property) => managersOf(property).some((manager) => manager.id === userId);
  let ended = [];

  if (kind === "inactivation") ended = properties.filter(isManagerOf);
  else if (originPropertyId && originPropertyId !== destinationPropertyId) {
    ended = properties.filter((property) => property.id === originPropertyId && isManagerOf(property));
  }

  const onlyManagerOf = ended.filter((property) => managersOf(property).length === 1);
  if (onlyManagerOf.length > 0) {
    throw managerChangeError(
      "USER_IS_LAST_PROPERTY_MANAGER",
      "O usuário é o último responsável de uma propriedade.",
      {
        propertyIds: onlyManagerOf.map((property) => property.id),
        // O nome de cada propriedade, para o bloqueio na tela (research D11).
        properties: onlyManagerOf.map((property) => ({
          propertyId: property.id,
          propertyName: property.name,
        })),
      },
    );
  }

  const endedAsPrimary = ended.filter(
    (property) => managersOf(property).find((manager) => manager.id === userId)?.primary,
  );
  if (!Array.isArray(primaryManagers)) throw validationError("primaryManagers");

  const newPrimaryByProperty = new Map();
  primaryManagers.forEach((item) => {
    const property = endedAsPrimary.find((candidate) => candidate.id === item?.propertyId);
    const stays = managersOf(property).some(
      (manager) => manager.id === item?.userId && manager.id !== userId,
    );
    if (!property || !stays || newPrimaryByProperty.has(property.id)) {
      throw validationError("primaryManagers");
    }
    newPrimaryByProperty.set(property.id, item.userId);
  });

  const withoutNewPrimary = endedAsPrimary.filter((property) => !newPrimaryByProperty.has(property.id));
  if (withoutNewPrimary.length > 0) {
    // Os nomes dos que ficam são os que o Serviço de Usuários acrescenta ao
    // repassar o 409 (research D9): o único chamador é o mock de Usuários.
    throw managerChangeError(
      "USER_IS_PRIMARY_PROPERTY_MANAGER",
      "O usuário é o responsável principal de uma propriedade com outros responsáveis.",
      {
        properties: withoutNewPrimary.map((property) => ({
          propertyId: property.id,
          propertyName: property.name,
          remainingManagers: managersOf(property)
            .filter((manager) => manager.id !== userId)
            .map(({ id, name, jobTitleName, linkPropertyName }) => ({
              id,
              ...(name ? { name } : {}),
              // Cargo e propriedade do vínculo, quando há (research D10).
              ...(jobTitleName ? { jobTitleName } : {}),
              ...(linkPropertyName ? { linkPropertyName } : {}),
            })),
        })),
      },
    );
  }

  const effects = ended.map((property) => ({
    property,
    change: "ended",
    newPrimaryUserId: newPrimaryByProperty.get(property.id),
  }));
  const warnings = [];
  const destination = properties.find((property) => property.id === destinationPropertyId);

  if (kind === "transfer" && ended.length > 0 && destination && !isManagerOf(destination)) {
    if (managersOf(destination).length >= PROPERTY_MANAGERS_LIMIT) {
      warnings.push({
        code: "PROPERTY_MANAGERS_LIMIT_REACHED",
        propertyId: destination.id,
        propertyName: destination.name,
      });
    } else {
      const { name } = managersOf(ended[0]).find((manager) => manager.id === userId);
      effects.push({ property: destination, change: "added", name });
    }
  }

  return { effects, warnings };
}

function describeEffects({ effects, warnings }) {
  return {
    effects: effects.map(({ property, change, newPrimaryUserId }) => ({
      propertyId: property.id,
      propertyName: property.name,
      change,
      ...(newPrimaryUserId ? { newPrimaryUserId } : {}),
    })),
    warnings,
  };
}

/**
 * Mock de `checkUserPropertyManagerChange`, operação interna do `org-api`
 * chamada pelo Serviço de Usuários (SPEC-013, research D5). Só o mock de
 * Usuários a usa: o aplicativo não chama operações internas. Devolve
 * `{ effects, warnings }` ou lança o 409 ou o 400.
 */
export function checkUserPropertyManagerChange(change) {
  return describeEffects(planUserManagerChange(change));
}

/**
 * Mock de `applyUserPropertyManagerChange`: confere de novo e aplica o efeito.
 * Cada propriedade alterada ganha uma versão nova.
 */
export function applyUserPropertyManagerChange(change) {
  const plan = planUserManagerChange(change);

  plan.effects.forEach(({ property, change: kind, newPrimaryUserId, name }) => {
    const current = managersOf(property);
    const next =
      kind === "ended"
        ? current
            .filter((manager) => manager.id !== change.userId)
            .map((manager) =>
              newPrimaryUserId ? { ...manager, primary: manager.id === newPrimaryUserId } : manager,
            )
        : [...current, { id: change.userId, name, primary: false }];
    const managers = Object.freeze(
      [...next.filter((manager) => manager.primary), ...next.filter((manager) => !manager.primary)].map(
        (manager) => Object.freeze({ ...manager }),
      ),
    );

    saveProperty(property, { managers });
  });

  return describeEffects(plan);
}
