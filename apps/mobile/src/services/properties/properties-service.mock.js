import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { PROPERTY_STATUS } from "./property-status";
import { mockLatency } from "../mocks/mock-latency";
import { findMockUploadedFileUri } from "../files/files-service.mock";
import {
  MOCK_PHOTO_URL_SCHEME,
  MOCK_PROPERTIES,
  PROPERTIES_PAGE_SIZE,
} from "../mocks/fixtures/properties-fixtures";
import { sectorRefsOfType } from "../mocks/property-type-sectors-store";
import { MOCK_ADDRESSES } from "../mocks/fixtures/users-fixtures";
import { countPropertyLinks } from "../users/users-service.mock";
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

// Propriedades criadas e editadas na execução atual. As fixtures são congeladas
// e compartilhadas; a versão vigente de cada uma fica aqui.
const createdProperties = [];
const propertyOverrides = new Map();

// Versão de cada propriedade, para o `ETag`. Sem entrada, a versão é 1.
const versions = new Map();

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

/**
 * Resposta no formato `Property`, com `photoUrl` resolvida e sem campos vazios.
 * Os setores são os vigentes do tipo, lidos a cada resposta (ADR-017).
 */
function present(property) {
  const photoUrl = photoUrlOf(property.photoFileId);
  // `teamSize` é só das fixtures, para os mocks de setores; não é do contrato.
  const { photoFileId, teamSize, ...rest } = property;

  return {
    ...rest,
    // Contado dos usuários do mock, como a lista de usuários da propriedade.
    collaboratorsCount: countPropertyLinks(property.id).linkedUsersCount,
    sectors: sectorRefsOfType(property.type),
    ...(photoFileId ? { photoFileId, photoUrl } : {}),
  };
}

function saveProperty(current, changes, historyDescription) {
  const property = Object.freeze({
    ...current,
    ...changes,
    history: Object.freeze([
      Object.freeze({
        occurredAt: new Date().toISOString(),
        description: historyDescription,
      }),
      ...current.history,
    ]),
  });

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

/**
 * `listProperties`. Sem `status`, só as ativas (RN-ORG-167 a RN-ORG-169). A busca ignora caixa, acento e a máscara do CNPJ. Ordena pelo
 * nome, em ordem crescente por padrão, como o contrato.
 */
export async function listProperties({
  page = 1,
  pageSize = PROPERTIES_PAGE_SIZE,
  search = "",
  filters = {},
  sortOrder = "asc",
} = {}) {
  await mockLatency();

  const normalizedSearch = normalizeSearchValue(search);
  const searchDigits = digitsOf(search);
  const filtered = allProperties().filter((property) => {
    const matchesSearch =
      !normalizedSearch ||
      normalizeSearchValue(property.name).includes(normalizedSearch) ||
      (searchDigits.length > 0 && property.document.includes(searchDigits));
    const matchesType = !filters.type || property.type === filters.type;
    const matchesRegion = !filters.region || property.region === filters.region;
    const matchesStatus = filters.status
      ? property.status === filters.status
      : property.status !== PROPERTY_STATUS.INACTIVE;

    return matchesSearch && matchesType && matchesRegion && matchesStatus;
  }).sort((a, b) => {
    const byName = a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" });
    return sortOrder === "desc" ? -byName : byName;
  });
  const totalItems = filtered.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    // A listagem pode omitir `history` e `sectors`.
    items: filtered.slice(start, start + pageSize).map((property) => {
      const { history, sectors, ...item } = present(property);
      return item;
    }),
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}

/** `getProperty`, com o `ETag` da versão atual. */
export async function getProperty(id) {
  await mockLatency();

  const property = findPropertyOrThrow(id);

  return { property: present(property), etag: etagOf(property.id) };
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
  "managerId",
  "phone",
  "email",
  "notes",
  "photoFileId",
  "photoDescription",
];
const UPDATE_FIELDS = CREATE_FIELDS.filter((field) => field !== "type");
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/**
 * Validação de `PropertyInput` e `PropertyUpdateInput`, com as recusas do
 * ADR-011: campo desconhecido, ausente ou inválido vira `VALIDATION_ERROR` com
 * `details.field`, sem ecoar o valor.
 */
function readPropertyInput(input = {}, { allowedFields }) {
  const unknownField = Object.keys(input).find(
    (field) => !allowedFields.includes(field),
  );
  if (unknownField) throw validationError(unknownField);

  const text = (field) => String(input[field] ?? "").trim();
  const values = Object.fromEntries(
    allowedFields.map((field) => [field, text(field)]),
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
  if (!MOCK_PROPERTY_MANAGERS.some((manager) => manager.id === values.managerId)) {
    throw validationError("managerId");
  }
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
  const manager = MOCK_PROPERTY_MANAGERS.find(
    (item) => item.id === values.managerId,
  );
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
    managerId: values.managerId,
    managerName: manager.name,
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

  const values = readPropertyInput(input, { allowedFields: CREATE_FIELDS });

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
    history: Object.freeze([
      Object.freeze({
        occurredAt: new Date().toISOString(),
        description: "Propriedade cadastrada no S.U.R.A.",
      }),
    ]),
  });

  createdProperties.unshift(property);

  return present(property);
}

/**
 * `updateProperty`. `type` é imutável e recusado com 400 (ADR-017); a
 * situação não muda pela edição e `status` é recusado (ADR-037); setores e
 * colaboradores não mudam; exige `If-Match`.
 */
export async function updateProperty(id, input = {}, { etag, roles } = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.PROPERTIES_UPDATE);

  const values = readPropertyInput(input, { allowedFields: UPDATE_FIELDS });

  assertCurrentVersion(current, etag, values.name);
  assertNotTheErrorScenario(values.name);
  assertDocumentIsAvailable(values.document, current.id);

  const property = saveProperty(
    current,
    toPropertyRecord(values),
    "Dados cadastrais atualizados",
  );

  return { property: present(property), etag: etagOf(property.id) };
}

/**
 * `inactivateProperty`. Bloqueada só por usuários com vínculo ativo
 * (RN-ORG-13); os convites pendentes não impedem e são informados à parte
 * (DOC-066; SPEC-005, D9).
 */
export async function inactivateProperty(id, { etag, roles } = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.PROPERTIES_UPDATE);
  assertCurrentVersion(current, etag);

  if (current.status === PROPERTY_STATUS.INACTIVE) {
    throw new ApiRequestError("Esta propriedade já está inativa.", {
      status: 409,
      code: "PROPERTY_ALREADY_INACTIVE",
    });
  }

  // As duas contagens vêm dos usuários do mock, como "Ver colaboradores".
  const { linkedUsersCount, pendingInvitationsCount } = countPropertyLinks(current.id);

  // Só os usuários bloqueiam; os convites pendentes seriam cancelados e vão
  // em `details.effects`, como no contrato (FEAT-ORG-001; SPEC-005, D9).
  if (linkedUsersCount > 0) {
    throw new ApiRequestError("A propriedade possui usuários com vínculo ativo.", {
      status: 409,
      code: "PROPERTY_HAS_LINKED_USERS",
      details: { linkedUsersCount, effects: { pendingInvitationsCount } },
    });
  }

  const property = saveProperty(
    current,
    { status: PROPERTY_STATUS.INACTIVE },
    "Propriedade inativada",
  );

  return { property: present(property), etag: etagOf(property.id) };
}

/**
 * `activateProperty`: reativa a propriedade inativa, sempre como `active`, com
 * o responsável escolhido (RN-ORG-10 e RN-ORG-31). Os vínculos anteriores não
 * voltam (RN-ORG-27). Propriedade ativa é 409 `PROPERTY_NOT_INACTIVE`; responsável ausente ou desconhecido é 400 em
 * `managerId`.
 */
export async function activateProperty(id, { managerId } = {}, { etag, roles } = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.PROPERTIES_UPDATE);
  // `managerId` ausente é erro do corpo, recusado antes das regras de estado.
  if (!managerId) throw validationError("managerId");
  assertCurrentVersion(current, etag);

  if (current.status !== PROPERTY_STATUS.INACTIVE) {
    throw new ApiRequestError("A propriedade não está inativa.", {
      status: 409,
      code: "PROPERTY_NOT_INACTIVE",
    });
  }

  const manager = MOCK_PROPERTY_MANAGERS.find((item) => item.id === managerId);
  if (!manager) throw validationError("managerId");

  const property = saveProperty(
    current,
    { status: PROPERTY_STATUS.ACTIVE, managerId: manager.id, managerName: manager.name },
    "Propriedade reativada",
  );

  return { property: present(property), etag: etagOf(property.id) };
}
