import { ApiRequestError } from "../http/errors";
import { isAdmin } from "../permissions/roles";
import { PROPERTY_STATUS } from "./property-status";
import { mockLatency } from "../mocks/mock-latency";
import {
  MOCK_PROPERTIES,
  PROPERTIES_PAGE_SIZE,
} from "../mocks/fixtures/properties-fixtures";
import {
  MOCK_PHOTO_DESCRIPTION_MAX_LENGTH,
  MOCK_PROPERTY_ERROR_NAME,
  MOCK_PROPERTY_MANAGERS,
  PROPERTY_MANAGER_OPTIONS,
  PROPERTY_STATUS_OPTIONS,
  PROPERTY_TYPE_OPTIONS,
  STATE_OPTIONS,
  findRegionByState,
} from "../mocks/fixtures/property-form-fixtures";

// Propriedades criadas durante a execucao atual. Como o mock nao tem backend,
// elas vivem apenas em memoria: recarregar o app volta ao estado das fixtures.
const createdProperties = [];

function normalizeSearchValue(value = "") {
  return value
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

// Simula o payload paginado que sera retornado pelo backend.
export async function listProperties({
  page = 1,
  pageSize = PROPERTIES_PAGE_SIZE,
  search = "",
  filters = {},
} = {}) {
  await mockLatency();

  const normalizedSearch = normalizeSearchValue(search);
  const allProperties = [...createdProperties, ...MOCK_PROPERTIES];
  const filteredProperties = allProperties.filter((property) => {
    const matchesSearch =
      !normalizedSearch ||
      normalizeSearchValue(property.name).includes(normalizedSearch) ||
      normalizeSearchValue(property.document).includes(normalizedSearch);
    const matchesType = !filters.type || property.type === filters.type;
    const matchesRegion = !filters.region || property.region === filters.region;

    return matchesSearch && matchesType && matchesRegion;
  });
  const totalItems = filteredProperties.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    items: filteredProperties.slice(start, start + pageSize),
    pagination: {
      page: safePage,
      pageSize,
      totalItems,
      totalPages,
    },
  };
}

// Consulta individual usada pela rota dinamica. Procurar tambem nas criadas em
// memoria garante que um cadastro novo possa ganhar uma tela de detalhes sem
// depender de um formato diferente do usado na listagem.
export async function getPropertyById(id) {
  await mockLatency();

  const normalizedId = String(id ?? "").trim();
  if (!normalizedId) return null;

  return (
    [...createdProperties, ...MOCK_PROPERTIES].find(
      (property) => property.id === normalizedId,
    ) ?? null
  );
}

// Opcoes de preenchimento do formulario. Vem do servico, e nao da tela, porque
// no backend real sao dados cadastrais (tipos, status e estados).
//
// Responsaveis nao entram aqui: sao muitos para caber em uma lista e o campo os
// busca por nome, em `searchPropertyManagers`.
export async function getPropertyFormOptions() {
  await mockLatency();

  return {
    types: PROPERTY_TYPE_OPTIONS,
    statuses: PROPERTY_STATUS_OPTIONS,
    states: STATE_OPTIONS,
  };
}

/** Quantos resultados a busca devolve quando nao pedem outro limite. */
export const MANAGER_SEARCH_DEFAULT_LIMIT = 8;

/**
 * Responsaveis cujo nome casa com o texto buscado.
 *
 * Simula uma consulta ao banco: quem chama recebe so a fatia que pediu, nunca a
 * fixture inteira. A comparacao ignora caixa e acento, para que "jose" encontre
 * "José".
 *
 * Cada resultado ja traz telefone e e-mail cadastrados, para o formulario
 * preencher o contato sem uma segunda ida ao servico.
 */
export async function searchPropertyManagers({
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
    : // Sem texto, devolve o inicio da lista: serve para o campo mostrar
      // sugestoes assim que recebe o foco.
      MOCK_PROPERTY_MANAGERS;

  // Copia rasa: a fixture e congelada e compartilhada, e quem consome nao deve
  // receber a mesma referencia.
  return matches.slice(0, safeLimit).map((manager) => ({ ...manager }));
}

function validationError(message, field) {
  return new ApiRequestError(message, {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
}

function digitsOf(value) {
  return String(value ?? "").replace(/\D/g, "");
}

/**
 * Cria uma propriedade.
 *
 * `context.roles` sao os papeis de quem esta criando. O backend real vai
 * deriva-los do proprio token e ignorar o que o cliente mandar; aqui chegam por
 * parametro porque o mock nao tem sessao para consultar. Esconder a opcao na
 * interface nao basta: esta funcao e chamavel direto.
 */
export async function createProperty(input = {}, context = {}) {
  const name = String(input.name ?? "").trim();
  const document = String(input.document ?? "").trim();
  const type = String(input.type ?? "").trim();
  const status = String(input.status ?? "").trim();
  const state = String(input.state ?? "").trim();
  const city = String(input.city ?? "").trim();
  const zipCode = String(input.zipCode ?? "").trim();
  const addressLine = String(input.addressLine ?? "").trim();
  const managerId = String(input.managerId ?? "").trim();
  const phone = String(input.phone ?? "").trim();
  const email = String(input.email ?? "").trim();
  const photoDescription = String(input.photoDescription ?? "").trim();

  await mockLatency();

  if (!name) throw validationError("Informe o nome da propriedade.", "name");

  if (!PROPERTY_TYPE_OPTIONS.some((option) => option.value === type)) {
    throw validationError("Selecione o tipo de propriedade.", "type");
  }

  if (digitsOf(document).length !== 14) {
    throw validationError("Informe um CNPJ com 14 dígitos.", "document");
  }

  if (!PROPERTY_STATUS_OPTIONS.some((option) => option.value === status)) {
    throw validationError("Selecione o status da propriedade.", "status");
  }

  if (digitsOf(zipCode).length !== 8) {
    throw validationError("Informe um CEP com 8 dígitos.", "zipCode");
  }

  if (!findRegionByState(state)) {
    throw validationError("Selecione o estado.", "state");
  }

  if (!city) throw validationError("Informe a cidade.", "city");

  if (!addressLine) {
    throw validationError("Informe o endereço completo.", "addressLine");
  }

  if (!PROPERTY_MANAGER_OPTIONS.some((option) => option.value === managerId)) {
    throw validationError("Selecione o responsável.", "managerId");
  }

  if (photoDescription.length > MOCK_PHOTO_DESCRIPTION_MAX_LENGTH) {
    throw validationError(
      `A descrição da foto deve ter no máximo ${MOCK_PHOTO_DESCRIPTION_MAX_LENGTH} caracteres.`,
      "photoDescription",
    );
  }

  // Autorização depois de toda a validação de campo: primeiro o usuário fica
  // sabendo o que está errado no formulário, depois o que não lhe é permitido.
  if (status === PROPERTY_STATUS.INACTIVE && !isAdmin(context.roles)) {
    throw new ApiRequestError(
      "Apenas administradores podem cadastrar uma propriedade como inativa.",
      {
        status: 403,
        code: "PROPERTY_STATUS_FORBIDDEN",
        details: { field: "status" },
      },
    );
  }

  if (name.toLowerCase() === MOCK_PROPERTY_ERROR_NAME) {
    throw new ApiRequestError("Erro interno do servidor.", {
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  }

  const isDuplicated = [...createdProperties, ...MOCK_PROPERTIES].some(
    (property) => digitsOf(property.document) === digitsOf(document),
  );

  if (isDuplicated) {
    throw new ApiRequestError("Já existe uma propriedade com este CNPJ.", {
      status: 409,
      code: "PROPERTY_ALREADY_EXISTS",
      details: { field: "document" },
    });
  }

  const property = Object.freeze({
    id: `property-nova-${createdProperties.length + 1}`,
    name,
    document,
    status,
    // Uma propriedade recem criada ainda nao tem equipe vinculada.
    collaboratorsCount: 0,
    type,
    region: findRegionByState(state),
    city,
    stateCode: state,
    state: STATE_OPTIONS.find((option) => option.value === state)?.label
      .replace(/^.. \u2014 /, "") ?? state,
    zipCode,
    addressLine,
    managerName:
      MOCK_PROPERTY_MANAGERS.find((manager) => manager.id === managerId)?.name ??
      "Respons\u00e1vel n\u00e3o informado",
    phone,
    email,
    photoKey: null,
    photoUri: input.photo?.uri ?? null,
    photoDescription,
    sectors: Object.freeze([]),
    rolesCount: 0,
    history: Object.freeze([
      Object.freeze({
        date: new Intl.DateTimeFormat("pt-BR").format(new Date()),
        description: "Propriedade cadastrada no S.U.R.A.",
      }),
    ]),
  });

  createdProperties.unshift(property);

  return property;
}
