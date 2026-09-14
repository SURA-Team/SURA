import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { isAdmin } from "../permissions/roles";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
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
import { buildLinkedUsers } from "../mocks/fixtures/property-users-fixtures";

// Propriedades criadas durante a execucao atual. Como o mock nao tem backend,
// elas vivem apenas em memoria: recarregar o app volta ao estado das fixtures.
const createdProperties = [];

// Edicoes da execucao atual, por identificador. As fixtures sao congeladas e
// compartilhadas, entao a versao editada fica aqui e substitui a original em
// toda leitura, sem que nada precise ser mutado no lugar.
const propertyOverrides = new Map();

// Usuarios vinculados, por propriedade. Cada lista nasce da contagem da
// propriedade na primeira vez que alguem a consulta, e a partir dai e ela quem
// manda: mover ou inativar alguem atualiza a lista e, junto, `collaboratorsCount`.
const linkedUsersByProperty = new Map();

/** Base completa da execucao atual, ja com as edicoes aplicadas. */
function allProperties() {
  return [...createdProperties, ...MOCK_PROPERTIES].map(
    (property) => propertyOverrides.get(property.id) ?? property,
  );
}

function findProperty(id) {
  const normalizedId = String(id ?? "").trim();

  return allProperties().find((property) => property.id === normalizedId);
}

function findPropertyOrThrow(id) {
  const property = findProperty(id);

  if (!property) {
    throw new ApiRequestError("Propriedade não encontrada.", {
      status: 404,
      code: "PROPERTY_NOT_FOUND",
    });
  }

  return property;
}

/**
 * Recusa quem nao pode alterar propriedades. `code` muda por operacao para que a
 * tela saiba exatamente o que foi negado.
 */
function assertCanUpdate(context, code, message) {
  if (
    findPermissionsByRoles(context?.roles).includes(PERMISSIONS.PROPERTIES_UPDATE)
  ) {
    return;
  }

  throw new ApiRequestError(message, { status: 403, code });
}

function linkedUsersOf(property) {
  if (!linkedUsersByProperty.has(property.id)) {
    linkedUsersByProperty.set(property.id, buildLinkedUsers(property));
  }

  return linkedUsersByProperty.get(property.id);
}

/** Grava a nova versao da propriedade, com uma entrada nova no historico. */
function saveProperty(current, changes, historyDescription) {
  const property = Object.freeze({
    ...current,
    ...changes,
    history: Object.freeze([
      Object.freeze({ date: today(), description: historyDescription }),
      ...current.history,
    ]),
  });

  propertyOverrides.set(property.id, property);

  return property;
}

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
  const filteredProperties = allProperties().filter((property) => {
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
    allProperties().find((property) => property.id === normalizedId) ?? null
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
 * Normaliza e valida o formulario de propriedade, compartilhado pelo cadastro e
 * pela edicao: as duas escritas gravam exatamente os mesmos campos e recusam as
 * mesmas coisas.
 *
 * Devolve os valores ja aparados, ou lanca `ApiRequestError` 400 com
 * `details.field` apontando o primeiro campo recusado.
 */
function readPropertyInput(input) {
  const values = {
    name: String(input.name ?? "").trim(),
    document: String(input.document ?? "").trim(),
    type: String(input.type ?? "").trim(),
    status: String(input.status ?? "").trim(),
    state: String(input.state ?? "").trim(),
    city: String(input.city ?? "").trim(),
    zipCode: String(input.zipCode ?? "").trim(),
    addressLine: String(input.addressLine ?? "").trim(),
    managerId: String(input.managerId ?? "").trim(),
    phone: String(input.phone ?? "").trim(),
    email: String(input.email ?? "").trim(),
    notes: String(input.notes ?? "").trim(),
    photoDescription: String(input.photoDescription ?? "").trim(),
  };

  if (!values.name) {
    throw validationError("Informe o nome da propriedade.", "name");
  }

  if (!PROPERTY_TYPE_OPTIONS.some((option) => option.value === values.type)) {
    throw validationError("Selecione o tipo de propriedade.", "type");
  }

  if (digitsOf(values.document).length !== 14) {
    throw validationError("Informe um CNPJ com 14 dígitos.", "document");
  }

  if (
    !PROPERTY_STATUS_OPTIONS.some((option) => option.value === values.status)
  ) {
    throw validationError("Selecione o status da propriedade.", "status");
  }

  if (digitsOf(values.zipCode).length !== 8) {
    throw validationError("Informe um CEP com 8 dígitos.", "zipCode");
  }

  if (!findRegionByState(values.state)) {
    throw validationError("Selecione o estado.", "state");
  }

  if (!values.city) throw validationError("Informe a cidade.", "city");

  if (!values.addressLine) {
    throw validationError("Informe o endereço completo.", "addressLine");
  }

  if (
    !PROPERTY_MANAGER_OPTIONS.some((option) => option.value === values.managerId)
  ) {
    throw validationError("Selecione o responsável.", "managerId");
  }

  if (values.photoDescription.length > MOCK_PHOTO_DESCRIPTION_MAX_LENGTH) {
    throw validationError(
      `A descrição da foto deve ter no máximo ${MOCK_PHOTO_DESCRIPTION_MAX_LENGTH} caracteres.`,
      "photoDescription",
    );
  }

  return values;
}

/** Nome por extenso do estado, sem a sigla que o rotulo da opcao carrega. */
function stateNameOf(state) {
  return (
    STATE_OPTIONS.find((option) => option.value === state)?.label.replace(
      /^.. — /,
      "",
    ) ?? state
  );
}

function managerNameOf(managerId) {
  return (
    MOCK_PROPERTY_MANAGERS.find((manager) => manager.id === managerId)?.name ??
    "Responsável não informado"
  );
}

/** Campos cadastrais derivados do formulario, iguais no cadastro e na edicao. */
function toPropertyRecord(values) {
  return {
    name: values.name,
    document: values.document,
    status: values.status,
    type: values.type,
    region: findRegionByState(values.state),
    city: values.city,
    stateCode: values.state,
    state: stateNameOf(values.state),
    zipCode: values.zipCode,
    addressLine: values.addressLine,
    managerId: values.managerId,
    managerName: managerNameOf(values.managerId),
    phone: values.phone,
    email: values.email,
    notes: values.notes,
    photoDescription: values.photoDescription,
  };
}

function today() {
  return new Intl.DateTimeFormat("pt-BR").format(new Date());
}

/** Cenario deterministico de erro interno, disparado pelo nome reservado. */
function assertNotTheErrorScenario(name) {
  if (name.toLowerCase() === MOCK_PROPERTY_ERROR_NAME) {
    throw new ApiRequestError("Erro interno do servidor.", {
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  }
}

/**
 * Recusa um CNPJ que ja pertence a outra propriedade. `ignoredId` e a propria
 * propriedade na edicao: salvar sem mexer no documento nao pode dar conflito
 * consigo mesma.
 */
function assertDocumentIsAvailable(document, ignoredId = null) {
  const isDuplicated = allProperties().some(
    (property) =>
      property.id !== ignoredId &&
      digitsOf(property.document) === digitsOf(document),
  );

  if (isDuplicated) {
    throw new ApiRequestError("Já existe uma propriedade com este CNPJ.", {
      status: 409,
      code: "PROPERTY_ALREADY_EXISTS",
      details: { field: "document" },
    });
  }
}

/**
 * Cadastrar uma propriedade ja como inativa e privilegio de administrador.
 *
 * A regra e so do cadastro: inativar uma propriedade que existe faz parte de
 * edita-la, e quem tem `structures.properties.update` pode. O que o RH nao faz e
 * criar uma unidade que ja nasce desativada.
 *
 * Roda depois de toda a validacao de campo: primeiro o usuario fica sabendo o
 * que esta errado no formulario, depois o que nao lhe e permitido.
 */
function assertCanCreateAsInactive(status, roles) {
  if (status !== PROPERTY_STATUS.INACTIVE || isAdmin(roles)) return;

  throw new ApiRequestError(
    "Apenas administradores podem cadastrar uma propriedade como inativa.",
    {
      status: 403,
      code: "PROPERTY_STATUS_FORBIDDEN",
      details: { field: "status" },
    },
  );
}

/**
 * Inativar nao se faz pela edicao, e por papel nenhum: e a acao "Inativar" da
 * tela de detalhes, que tem o seu proprio fluxo. Salvar o formulario nao pode
 * desativar uma unidade de carona com a correcao de outro campo.
 *
 * Quem ja esta inativa continua podendo ser salva assim — nada muda de estado.
 * Reativar pela edicao e livre: o que a regra protege e a saida de servico, nao
 * a volta.
 */
function assertStatusTransition(status, currentStatus) {
  if (status !== PROPERTY_STATUS.INACTIVE) return;
  if (currentStatus === PROPERTY_STATUS.INACTIVE) return;

  throw new ApiRequestError(
    "Inativar uma propriedade é feito pela ação Inativar, não pela edição.",
    {
      status: 403,
      code: "PROPERTY_STATUS_TRANSITION_FORBIDDEN",
      details: { field: "status" },
    },
  );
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
  await mockLatency();

  const values = readPropertyInput(input);

  assertCanCreateAsInactive(values.status, context.roles);
  assertNotTheErrorScenario(values.name);
  assertDocumentIsAvailable(values.document);

  const property = Object.freeze({
    id: `property-nova-${createdProperties.length + 1}`,
    ...toPropertyRecord(values),
    // Uma propriedade recem criada ainda nao tem equipe vinculada.
    collaboratorsCount: 0,
    photoKey: null,
    photoUri: input.photo?.uri ?? null,
    sectors: Object.freeze([]),
    rolesCount: 0,
    history: Object.freeze([
      Object.freeze({
        date: today(),
        description: "Propriedade cadastrada no S.U.R.A.",
      }),
    ]),
  });

  createdProperties.unshift(property);

  return property;
}

/**
 * Resolve a foto da propriedade editada a partir do que o formulario devolveu.
 *
 * - `null`: a foto foi removida.
 * - `{ isCurrent: true }`: a que ja estava gravada continua valendo.
 * - `{ uri }`: uma nova imagem foi escolhida. No backend real ela seria enviada
 *   e viraria uma chave; aqui fica so a URI local, como no cadastro.
 */
function resolvePhoto(photo, current) {
  if (!photo) return { photoKey: null, photoUri: null };

  if (photo.isCurrent) {
    return { photoKey: current.photoKey, photoUri: current.photoUri };
  }

  return { photoKey: null, photoUri: photo.uri ?? null };
}

/**
 * Edita uma propriedade existente.
 *
 * Assim como em `createProperty`, `context.roles` chega por parametro porque o
 * mock nao tem sessao: o backend real deriva os papeis do token. Esconder o
 * lapis na interface nao basta, entao a permissao de edicao e conferida aqui —
 * antes da validacao de campo, porque a recusa e da operacao inteira e nao de
 * um campo em particular.
 *
 * Equipe, setores e cargos nao passam pelo formulario e sao preservados; o
 * historico ganha uma entrada da edicao.
 */
export async function updateProperty(id, input = {}, context = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(id);

  assertCanUpdate(
    context,
    "PROPERTY_UPDATE_FORBIDDEN",
    "Seu perfil não tem permissão para editar propriedades.",
  );

  const values = readPropertyInput(input);

  assertStatusTransition(values.status, current.status);
  assertNotTheErrorScenario(values.name);
  assertDocumentIsAvailable(values.document, current.id);

  return saveProperty(
    current,
    { ...toPropertyRecord(values), ...resolvePhoto(input.photo, current) },
    "Dados cadastrais atualizados no S.U.R.A.",
  );
}

function pluralizeUsers(count) {
  return count === 1 ? "1 colaborador" : `${count} colaboradores`;
}

/**
 * Usuarios vinculados a uma propriedade, para a tela de colaboradores
 * vinculados.
 *
 * CPF e e-mail sao dado pessoal e so vao para quem tem
 * `people.collaborators.personal-data.read` (administrador e RH). Para os demais
 * os campos nem existem na resposta — esconder so na tela deixaria o dado
 * trafegando e guardado no aparelho. O backend real precisa aplicar a mesma
 * regra no servidor.
 *
 * Devolve copias rasas: a lista interna e o estado do mock, e quem consome nao
 * deve conseguir altera-la por referencia.
 */
export async function listPropertyLinkedUsers(propertyId, context = {}) {
  await mockLatency();

  const property = findPropertyOrThrow(propertyId);
  const canReadPersonalData = findPermissionsByRoles(context?.roles).includes(
    PERMISSIONS.COLLABORATORS_PERSONAL_DATA_READ,
  );

  return linkedUsersOf(property).map((user) => {
    if (canReadPersonalData) return { ...user };

    const { cpf, email, ...publicData } = user;
    return publicData;
  });
}

/**
 * Inativa uma propriedade.
 *
 * E o unico caminho para `inactive` depois do cadastro: a edicao recusa essa
 * transicao. A confirmacao digitando o nome e da interface — o servidor so
 * precisa saber que a acao foi pedida por quem pode.
 *
 * Uma propriedade com usuarios vinculados nao e inativada: eles ficariam presos
 * a uma unidade fora de servico. A recusa traz a contagem em `details`, para a
 * tela conduzir o usuario ao desvinculo mesmo que a sua copia esteja
 * desatualizada.
 */
export async function inactivateProperty(id, context = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(id);

  assertCanUpdate(
    context,
    "PROPERTY_INACTIVATE_FORBIDDEN",
    "Seu perfil não tem permissão para inativar propriedades.",
  );

  if (current.status === PROPERTY_STATUS.INACTIVE) {
    throw new ApiRequestError("Esta propriedade já está inativa.", {
      status: 409,
      code: "PROPERTY_ALREADY_INACTIVE",
    });
  }

  const linkedUsersCount = linkedUsersOf(current).length;

  if (linkedUsersCount > 0) {
    throw new ApiRequestError(
      "Desvincule os colaboradores antes de inativar a propriedade.",
      {
        status: 409,
        code: "PROPERTY_HAS_LINKED_USERS",
        details: { linkedUsersCount },
      },
    );
  }

  return saveProperty(
    current,
    { status: PROPERTY_STATUS.INACTIVE },
    "Propriedade inativada no S.U.R.A.",
  );
}

/**
 * Confere a selecao de usuarios de uma operacao de desvinculo e devolve os
 * identificadores sem repeticao. Todos precisam estar vinculados a propriedade:
 * um id de fora e recusado inteiro, sem aplicar a parte valida.
 */
function readUserSelection(property, userIds) {
  const ids = [...new Set(Array.isArray(userIds) ? userIds : [])];

  if (ids.length === 0) {
    throw validationError("Selecione ao menos um colaborador.", "userIds");
  }

  const linkedIds = new Set(linkedUsersOf(property).map((user) => user.id));

  if (ids.some((userId) => !linkedIds.has(userId))) {
    throw validationError(
      "Algum dos colaboradores selecionados não está vinculado a esta propriedade.",
      "userIds",
    );
  }

  return new Set(ids);
}

function assertCanUnlinkUsers(context) {
  assertCanUpdate(
    context,
    "PROPERTY_USERS_UPDATE_FORBIDDEN",
    "Seu perfil não tem permissão para desvincular colaboradores.",
  );
}

/**
 * Inativa usuarios vinculados a uma propriedade, tirando-os dela.
 *
 * No backend real isso e uma operacao do cadastro de usuarios, que ainda nao
 * existe no app; aqui a pessoa so deixa de constar na propriedade.
 *
 * Devolve a propriedade atualizada.
 */
export async function inactivateLinkedUsers(propertyId, userIds, context = {}) {
  await mockLatency();

  const current = findPropertyOrThrow(propertyId);

  assertCanUnlinkUsers(context);

  const selected = readUserSelection(current, userIds);
  const remaining = linkedUsersOf(current).filter(
    (user) => !selected.has(user.id),
  );

  linkedUsersByProperty.set(current.id, remaining);

  return saveProperty(
    current,
    { collaboratorsCount: remaining.length },
    `${pluralizeUsers(selected.size)} inativado${selected.size === 1 ? "" : "s"}`,
  );
}

/**
 * Move usuarios vinculados para outra propriedade.
 *
 * O destino precisa existir, ser outra propriedade e nao estar inativo — mover
 * alguem para uma unidade desativada so trocaria o problema de lugar. As duas
 * propriedades ganham uma entrada no historico.
 *
 * Devolve a propriedade de origem atualizada.
 */
export async function moveLinkedUsers(
  propertyId,
  userIds,
  targetPropertyId,
  context = {},
) {
  await mockLatency();

  const current = findPropertyOrThrow(propertyId);

  assertCanUnlinkUsers(context);

  const selected = readUserSelection(current, userIds);
  const target = findProperty(targetPropertyId);

  if (!target || target.id === current.id) {
    throw validationError(
      "Selecione a propriedade de destino.",
      "targetPropertyId",
    );
  }

  if (target.status === PROPERTY_STATUS.INACTIVE) {
    throw new ApiRequestError(
      "Não é possível mover colaboradores para uma propriedade inativa.",
      {
        status: 409,
        code: "TARGET_PROPERTY_INACTIVE",
        details: { field: "targetPropertyId" },
      },
    );
  }

  const users = linkedUsersOf(current);
  const moved = users.filter((user) => selected.has(user.id));
  const remaining = users.filter((user) => !selected.has(user.id));
  // Monta a lista do destino antes de acrescentar: se ela ainda nao existisse,
  // nasceria da contagem ja somada e duplicaria gente.
  const targetUsers = [...linkedUsersOf(target), ...moved];

  linkedUsersByProperty.set(current.id, remaining);
  linkedUsersByProperty.set(target.id, targetUsers);

  const movedLabel = pluralizeUsers(moved.length);

  saveProperty(
    target,
    { collaboratorsCount: targetUsers.length },
    `${movedLabel} recebido${moved.length === 1 ? "" : "s"} de ${current.name}`,
  );

  return saveProperty(
    current,
    { collaboratorsCount: remaining.length },
    `${movedLabel} movido${moved.length === 1 ? "" : "s"} para ${target.name}`,
  );
}
