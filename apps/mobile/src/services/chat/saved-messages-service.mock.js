import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { mockLatency } from "../mocks/mock-latency";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import {
  CHANNEL_KIND,
  CHAT_CURSOR_LIMIT,
  CHAT_ERROR_CODES,
  CHAT_MAX_PAGE_SIZE,
  CONVERSATION_TYPE,
  PARTICIPANT_ROLE,
  PIN_DURATION,
  SAVED_MESSAGES_ERROR_CODES,
  SAVED_MESSAGES_REALTIME_EVENT,
} from "./chat-types";
import * as chatMock from "./chat-service.mock";
import {
  buildMockRealtimeEvent,
  publishMockRealtimeEvent,
} from "./realtime/realtime-client.mock";

// Mock de cliente das mensagens fixadas, favoritas e categorias (SPEC-034,
// ADR-021), com o comportamento mínimo do contrato `chat.openapi.yaml` 0.5.0:
// quem fixa (`canPinMessages`), o prazo conferido na leitura, o limite de 3, a
// lista filtrada pela entrada de cada um (DEC-017 q3), o evento
// `conversation.pinnedMessagesUpdated`, as favoritas e as categorias pessoais,
// com as recusas 400, 403, 404 e 409. Guarda tudo em memória.
//
// A conversa e a mensagem vêm das operações públicas do mock do Chat
// (`getConversation`, `listConversationMessages` e
// `listConversationParticipants`), sem ler o estado interno dele. Do lado de
// lá, o mock do Chat só chama `mockCanPinMessages` e `presentMockPinnedMessages`
// para preencher `viewer.canPinMessages` e `pinnedMessages` (plano, "Arquivos
// divididos com a SPEC-031").
//
// A mensagem fixada, favorita ou categorizada é guardada como estava na
// marcação; a edição e a exclusão do mock do Chat (SPEC-031) chamam
// `syncMockSavedMessage`, que troca o texto da guardada ou tira a excluída de
// tudo (T068 e T069). Com a SPEC-026, o mock do Chat abre a conversa também a
// quem saiu (`viewer.leftAt`); favoritar e categorizar continuam exigindo a
// participação vigente (D-034-3): quem saiu recebe 404 `CONVERSATION_NOT_FOUND`.
//
// Os testes chamam `resetSavedMessagesMock` junto com `resetChatMock`.

// Regras do servidor repetidas só no mock (pesquisa, R3 e R10).
const MAX_PINNED_MESSAGES = 3;
const MAX_CATEGORIES = 20;
const CATEGORY_NAME_MAX_LENGTH = 40;
const ID_MAX_LENGTH = 64;
const HOUR_MS = 60 * 60 * 1000;
const DURATION_MS = Object.freeze({
  [PIN_DURATION.ONE_DAY]: 24 * HOUR_MS,
  [PIN_DURATION.SEVEN_DAYS]: 7 * 24 * HOUR_MS,
  [PIN_DURATION.ALWAYS]: null,
});

// `{ conversationId, messageId, message, duration, pinnedAt, expiresAt, order }`.
let pins;
// `userId:messageId` -> `{ createdAt }`.
let favorites;
// `{ id, ownerId, name, nameKey, createdAt }`, da mais antiga para a mais nova.
let categories;
// `{ categoryId, messageId, ownerId, createdAt }`.
let marks;
// `userId:messageId` -> `{ message, conversation }`, como estavam na marcação.
let savedMessages;
let sequence;

/** Volta ao estado inicial. Só para os testes automatizados. */
export function resetSavedMessagesMock() {
  pins = [];
  favorites = new Map();
  categories = [];
  marks = [];
  savedMessages = new Map();
  sequence = 0;
}

resetSavedMessagesMock();

const nowIso = () => new Date().toISOString();
const keyOf = (userId, messageId) => `${userId}:${messageId}`;

function nextId(prefix) {
  sequence += 1;

  return `${prefix}-mock-${sequence}`;
}

function viewerIdOf(context) {
  return String(context?.userId ?? "");
}

function hasPermission(context, permission) {
  return findPermissionsByRoles(context?.roles).includes(permission);
}

// --- Erros -------------------------------------------------------------------

function error(status, code, message, details) {
  return new ApiRequestError(message, { status, code, details });
}

function validationError(field) {
  return error(400, "VALIDATION_ERROR", "Um ou mais campos são inválidos.", { field });
}

function forbidden(permission) {
  return error(403, "FORBIDDEN", "Você não tem permissão para esta ação.", {
    requiredPermission: permission,
  });
}

function actionNotAllowed() {
  return error(
    409,
    CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
    "Esta ação não está disponível nesta conversa.",
  );
}

function conversationNotFound() {
  return error(404, CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND, "Conversa não encontrada.");
}

function messageNotFound() {
  return error(404, SAVED_MESSAGES_ERROR_CODES.MESSAGE_NOT_FOUND, "Mensagem não encontrada.");
}

function pinLimitReached() {
  return error(
    409,
    SAVED_MESSAGES_ERROR_CODES.PINNED_MESSAGES_LIMIT_REACHED,
    "A conversa já tem 3 mensagens fixadas.",
  );
}

function categoryNotFound() {
  return error(
    404,
    SAVED_MESSAGES_ERROR_CODES.MESSAGE_CATEGORY_NOT_FOUND,
    "Categoria não encontrada.",
  );
}

function categoryNameTaken() {
  return error(
    409,
    SAVED_MESSAGES_ERROR_CODES.MESSAGE_CATEGORY_NAME_TAKEN,
    "Já existe uma categoria com esse nome.",
  );
}

function categoryLimitReached() {
  return error(
    409,
    SAVED_MESSAGES_ERROR_CODES.MESSAGE_CATEGORY_LIMIT_REACHED,
    "Você já tem 20 categorias.",
  );
}

// --- Quem fixa (`canPinMessages`) ----------------------------------------------

/**
 * `ConversationViewer.canPinMessages` (DEC-008 q2, ADR-063): na conversa 1 pra
 * 1, os dois; no grupo, o dono; no canal manual, o dono ou quem tem
 * `chat.channels.manage`; no canal geral e no da propriedade, quem tem
 * `chat.channels.manage`. Sempre falso na conversa só leitura. Chamada pelo
 * mock do Chat ao montar `viewer`.
 */
export function mockCanPinMessages(conversation, period, readOnly, context) {
  if (readOnly || !period) return false;

  const isOwner = period.role === PARTICIPANT_ROLE.OWNER;

  if (conversation.type === CONVERSATION_TYPE.DIRECT) return true;
  if (conversation.type === CONVERSATION_TYPE.GROUP) return isOwner;
  if (conversation.channelKind === CHANNEL_KIND.MANUAL && isOwner) return true;

  return hasPermission(context, PERMISSIONS.CHAT_CHANNELS_MANAGE);
}

/**
 * Recusa de quem não fixa, no padrão de `sendMessage`: canal sem a permissão e
 * sem ser o dono do canal manual, 403; grupo sem ser o dono ou conversa só
 * leitura, 409 (pesquisa, R2).
 */
function requireCanPin(conversation, context) {
  if (conversation.viewer?.canPinMessages) return;

  const isManualOwner =
    conversation.channelKind === CHANNEL_KIND.MANUAL &&
    conversation.viewer?.role === PARTICIPANT_ROLE.OWNER;

  if (
    conversation.type === CONVERSATION_TYPE.CHANNEL &&
    !isManualOwner &&
    !hasPermission(context, PERMISSIONS.CHAT_CHANNELS_MANAGE)
  ) {
    throw forbidden(PERMISSIONS.CHAT_CHANNELS_MANAGE);
  }

  throw actionNotAllowed();
}

// --- Leitura da conversa e da mensagem -------------------------------------------

function readPathId(value, onInvalid) {
  const id = typeof value === "string" ? value.trim() : "";
  if (!id || id.length > ID_MAX_LENGTH) throw onInvalid();

  return id;
}

/** A `Message` que quem pergunta lê na conversa, sem os campos pessoais; senão, 404. */
async function findReadableMessage(conversationId, messageId, context) {
  let afterSeq = 0;

  for (;;) {
    const page = await chatMock.listConversationMessages(
      conversationId,
      { afterSeq, limit: CHAT_MAX_PAGE_SIZE },
      context,
    );
    const found = page.items.find((item) => item.id === messageId);
    // A excluída (SPEC-031) responde como inexistente (D-034-4).
    if (found?.deletion) throw messageNotFound();
    if (found) {
      const { clientMessageId: _authorOnly, viewerMarks: _personal, ...message } = found;
      return message;
    }
    if (!page.hasMore || page.items.length === 0) throw messageNotFound();

    afterSeq = page.items[page.items.length - 1].seq;
  }
}

/** A conversa e a mensagem que quem pergunta lê hoje, ou o 404 correspondente. */
async function readConversationAndMessage(conversationId, messageId, context) {
  const conversation = await chatMock.getConversation(conversationId, context);
  // Quem saiu ainda lê pela SPEC-026, mas não marca (D-034-3).
  if (conversation.viewer?.leftAt) throw conversationNotFound();
  const id = readPathId(messageId, messageNotFound);
  const message = await findReadableMessage(conversation.id, id, context);

  return { conversation, message };
}

/** `SavedMessageConversation`: os campos de `ConversationSummary` que dizem de onde veio. */
function savedConversationOf(conversation) {
  const result = { id: conversation.id, type: conversation.type };

  for (const field of ["channelKind", "name", "counterpart", "property"]) {
    if (conversation[field] !== undefined) result[field] = conversation[field];
  }

  return result;
}

function rememberSavedMessage(userId, conversation, message) {
  savedMessages.set(keyOf(userId, message.id), {
    message,
    conversation: savedConversationOf(conversation),
  });
}

// --- Fixadas ---------------------------------------------------------------------

// Desempate da ordem das fixadas feitas no mesmo milissegundo.
function nextPinOrder() {
  sequence += 1;

  return sequence;
}

function isCurrentPin(pin, now = Date.now()) {
  return !pin.expiresAt || Date.parse(pin.expiresAt) > now;
}

function currentPinsOf(conversationId) {
  return pins.filter((pin) => pin.conversationId === conversationId && isCurrentPin(pin));
}

function presentPin(pin) {
  const presented = { message: pin.message, duration: pin.duration, pinnedAt: pin.pinnedAt };
  if (pin.expiresAt) presented.expiresAt = pin.expiresAt;

  return presented;
}

/** As fixadas vigentes que quem entrou em `joinedAt` lê, da fixada mais recentemente. */
function pinnedMessagesFor(conversationId, joinedAt) {
  return currentPinsOf(conversationId)
    .filter((pin) => !joinedAt || pin.message.createdAt >= joinedAt)
    .sort((a, b) => b.order - a.order)
    .map(presentPin);
}

/**
 * `Conversation.pinnedMessages` de quem participa hoje (`period` do mock do
 * Chat). Chamada pelo mock do Chat ao montar a conversa.
 */
export function presentMockPinnedMessages(conversationId, period) {
  if (!period) return undefined;

  return pinnedMessagesFor(conversationId, period.joinedAt);
}

/** Entrega `conversation.pinnedMessagesUpdated` aos participantes de hoje, cada um com a sua lista. */
async function publishPinnedMessages(conversationId, context) {
  const page = await chatMock.listConversationParticipants(
    conversationId,
    { page: 1, pageSize: CHAT_MAX_PAGE_SIZE },
    context,
  );
  const joinedAtOf = new Map(page.items.map((item) => [item.profile.id, item.joinedAt]));

  publishMockRealtimeEvent([...joinedAtOf.keys()], (userId) =>
    buildMockRealtimeEvent(SAVED_MESSAGES_REALTIME_EVENT.PINNED_MESSAGES_UPDATED, {
      conversationId,
      pinnedMessages: pinnedMessagesFor(conversationId, joinedAtOf.get(userId)),
    }),
  );
}

function readDuration(duration) {
  if (!Object.values(PIN_DURATION).includes(duration)) throw validationError("duration");

  return duration;
}

/**
 * `pinMessage`: fixa, ou troca o tempo da já fixada sem ocupar outra vaga. Com 3
 * vigentes, se quem fixa não vê ao menos uma (entrou depois dela), a nova substitui a
 * fixada há mais tempo entre as que ele não vê, com um evento só; se vê as 3, 409
 * (decisão da Tech Lead de 2026-12-14; pesquisa, R4).
 */
export async function pinMessage(conversationId, messageId, { duration } = {}, context = {}) {
  await mockLatency();
  const chosen = readDuration(duration);
  const conversation = await chatMock.getConversation(conversationId, context);
  requireCanPin(conversation, context);
  const id = readPathId(messageId, messageNotFound);
  const message = await findReadableMessage(conversation.id, id, context);

  // As vencidas saem na próxima fixação da conversa (pesquisa, R3).
  pins = pins.filter((pin) => pin.conversationId !== conversation.id || isCurrentPin(pin));

  const existing = pins.find((pin) => pin.messageId === message.id);
  if (!existing && currentPinsOf(conversation.id).length >= MAX_PINNED_MESSAGES) {
    const replaced = await oldestHiddenPin(conversation.id, context);
    pins = pins.filter((item) => item !== replaced);
  }

  const now = Date.now();
  const lifetime = DURATION_MS[chosen];
  const pin = existing ?? { conversationId: conversation.id, messageId: message.id };
  Object.assign(pin, {
    message,
    duration: chosen,
    pinnedAt: new Date(now).toISOString(),
    expiresAt: lifetime === null ? null : new Date(now + lifetime).toISOString(),
    order: nextPinOrder(),
  });
  if (!existing) pins.push(pin);

  await publishPinnedMessages(conversation.id, context);

  return { items: pinnedMessagesFor(conversation.id, await joinedAtOfViewer(conversation.id, context)) };
}

/** A fixada que a nova substitui: a fixada há mais tempo entre as que quem fixa não vê. */
async function oldestHiddenPin(conversationId, context) {
  const joinedAt = await joinedAtOfViewer(conversationId, context);
  const [oldest] = currentPinsOf(conversationId)
    .filter((pin) => joinedAt && pin.message.createdAt < joinedAt)
    .sort((a, b) => a.order - b.order);
  if (!oldest) throw pinLimitReached();

  return oldest;
}

async function joinedAtOfViewer(conversationId, context) {
  const page = await chatMock.listConversationParticipants(
    conversationId,
    { page: 1, pageSize: CHAT_MAX_PAGE_SIZE },
    context,
  );

  return page.items.find((item) => item.profile.id === viewerIdOf(context))?.joinedAt;
}

/** `unpinMessage`: sem fixação vigente, nada muda e não há evento. */
export async function unpinMessage(conversationId, messageId, context = {}) {
  await mockLatency();
  const conversation = await chatMock.getConversation(conversationId, context);
  requireCanPin(conversation, context);
  const id = readPathId(messageId, messageNotFound);
  const message = await findReadableMessage(conversation.id, id, context);

  const pin = pins.find((item) => item.messageId === message.id);
  if (!pin) return null;

  pins = pins.filter((item) => item !== pin);
  if (isCurrentPin(pin)) await publishPinnedMessages(conversation.id, context);

  return null;
}

// --- Favoritas -------------------------------------------------------------------

/** `favoriteMessage`: favoritar de novo não muda nada. */
export async function favoriteMessage(conversationId, messageId, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const { conversation, message } = await readConversationAndMessage(
    conversationId,
    messageId,
    context,
  );
  const key = keyOf(viewerId, message.id);

  rememberSavedMessage(viewerId, conversation, message);
  if (!favorites.has(key)) favorites.set(key, { createdAt: nowIso() });

  return null;
}

/** `unfavoriteMessage`: só mexe na marcação de quem pergunta, sem conferir a conversa. */
export async function unfavoriteMessage(_conversationId, messageId, context = {}) {
  await mockLatency();
  favorites.delete(keyOf(viewerIdOf(context), String(messageId ?? "")));

  return null;
}

// --- Categorias ------------------------------------------------------------------

function hasForbiddenControlCharacter(text) {
  return Array.from(text).some((char) => {
    const code = char.codePointAt(0);

    return code <= 0x1f || (code >= 0x7f && code <= 0x9f);
  });
}

/** O nome como foi escrito, sem os espaços das pontas: 1 a 40 pontos de código. */
function readCategoryName(name) {
  if (typeof name !== "string") throw validationError("name");

  const trimmed = name.trim();
  const length = Array.from(trimmed).length;
  if (length < 1 || length > CATEGORY_NAME_MAX_LENGTH || hasForbiddenControlCharacter(trimmed)) {
    throw validationError("name");
  }

  return trimmed;
}

/**
 * Base do nome repetido (pesquisa, R10): NFKC, espaços internos reduzidos a um
 * e minúsculas. Acento conta. O servidor usa `casefold()`, um pouco mais amplo.
 */
function categoryNameKey(name) {
  return name.normalize("NFKC").replace(/\s+/g, " ").toLowerCase();
}

function ownCategories(viewerId) {
  return categories.filter((category) => category.ownerId === viewerId);
}

/** A categoria de quem pergunta; a de outra pessoa responde como inexistente. */
function findOwnCategory(categoryId, viewerId) {
  const category = categories.find((item) => item.id === categoryId);
  if (!category || category.ownerId !== viewerId) throw categoryNotFound();

  return category;
}

function marksOfCategory(categoryId) {
  return marks.filter((mark) => mark.categoryId === categoryId);
}

function presentCategory(category) {
  return {
    id: category.id,
    name: category.name,
    messagesCount: marksOfCategory(category.id).length,
    createdAt: category.createdAt,
  };
}

function requireNameAvailable(viewerId, nameKey, exceptId = null) {
  const taken = ownCategories(viewerId).some(
    (category) => category.nameKey === nameKey && category.id !== exceptId,
  );
  if (taken) throw categoryNameTaken();
}

/** `listMessageCategories`: da mais antiga para a mais nova, com `maxCategories`. */
export async function listMessageCategories(context = {}) {
  await mockLatency();

  return {
    items: ownCategories(viewerIdOf(context)).map(presentCategory),
    maxCategories: MAX_CATEGORIES,
  };
}

/** `createMessageCategory`. */
export async function createMessageCategory({ name } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const categoryName = readCategoryName(name);
  const nameKey = categoryNameKey(categoryName);

  requireNameAvailable(viewerId, nameKey);
  if (ownCategories(viewerId).length >= MAX_CATEGORIES) throw categoryLimitReached();

  const category = {
    id: nextId("cat"),
    ownerId: viewerId,
    name: categoryName,
    nameKey,
    createdAt: nowIso(),
  };
  categories.push(category);

  return presentCategory(category);
}

/** `renameMessageCategory`: o mesmo nome, ou só outras maiúsculas, é aceito. */
export async function renameMessageCategory(categoryId, { name } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const categoryName = readCategoryName(name);
  const category = findOwnCategory(categoryId, viewerId);
  const nameKey = categoryNameKey(categoryName);

  requireNameAvailable(viewerId, nameKey, category.id);
  category.name = categoryName;
  category.nameKey = nameKey;

  return presentCategory(category);
}

/** `deleteMessageCategory`: tira as marcações; as mensagens continuam. */
export async function deleteMessageCategory(categoryId, context = {}) {
  await mockLatency();
  const category = findOwnCategory(categoryId, viewerIdOf(context));

  categories = categories.filter((item) => item !== category);
  marks = marks.filter((mark) => mark.categoryId !== category.id);

  return null;
}

function readCategoryIds(categoryIds) {
  if (!Array.isArray(categoryIds) || categoryIds.length > MAX_CATEGORIES) {
    throw validationError("categoryIds");
  }

  const valid = categoryIds.every(
    (id) => typeof id === "string" && id.length >= 1 && id.length <= ID_MAX_LENGTH,
  );
  if (!valid || new Set(categoryIds).size !== categoryIds.length) {
    throw validationError("categoryIds");
  }

  return categoryIds;
}

/** `setMessageCategories`: troca as categorias de quem pergunta na mensagem pelas pedidas. */
export async function setMessageCategories(
  conversationId,
  messageId,
  { categoryIds } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const ids = readCategoryIds(categoryIds);
  const { conversation, message } = await readConversationAndMessage(
    conversationId,
    messageId,
    context,
  );
  for (const id of ids) findOwnCategory(id, viewerId);

  const kept = marks.filter(
    (mark) =>
      !(mark.ownerId === viewerId && mark.messageId === message.id) || ids.includes(mark.categoryId),
  );
  const createdAt = nowIso();
  const added = ids
    .filter((id) => !kept.some((mark) => mark.categoryId === id && mark.messageId === message.id))
    .map((id) => ({ categoryId: id, messageId: message.id, ownerId: viewerId, createdAt }));

  marks = [...kept, ...added];
  rememberSavedMessage(viewerId, conversation, message);

  return null;
}

// --- Listas de mensagens salvas --------------------------------------------------

/**
 * A mensagem com o `viewerMarks` de quem pergunta, como `listConversationMessages`
 * a devolve (N5, T045). Usada pelo mock do Serviço de Chat.
 */
export function withMockViewerMarks(message, viewerId) {
  // A excluída vem sem `viewerMarks` (fora da lista fechada da SPEC-031).
  if (message.deletion) return message;

  return { ...message, viewerMarks: viewerMarksOf(viewerId, message.id) };
}

/**
 * A mensagem mudou pelo `editMessage` ou `deleteMessage` do mock do Chat
 * (SPEC-031). A editada continua fixada, favorita e categorizada, com o texto
 * novo (T069). A excluída sai das fixadas, das favoritas e das categorias de
 * todos; se estava fixada e vigente, a vaga fica livre e os participantes
 * recebem `conversation.pinnedMessagesUpdated` (T068).
 *
 * @param {object} message a `Message` como ficou.
 * @param {object} context quem mudou, participante da conversa.
 */
export async function syncMockSavedMessage(message, context = {}) {
  if (!message?.id) return;

  if (!message.deletion) {
    const update = (stored) => {
      const next = { ...stored, body: message.body };
      for (const field of ["editedAt", "linkPreview"]) {
        if (message[field] === undefined) delete next[field];
        else next[field] = message[field];
      }
      return next;
    };
    for (const pin of pins) if (pin.messageId === message.id) pin.message = update(pin.message);
    for (const [key, saved] of savedMessages) {
      if (saved.message.id === message.id) savedMessages.set(key, { ...saved, message: update(saved.message) });
    }
    return;
  }

  const wasPinned = pins.some((pin) => pin.messageId === message.id && isCurrentPin(pin));
  pins = pins.filter((pin) => pin.messageId !== message.id);
  marks = marks.filter((mark) => mark.messageId !== message.id);
  for (const key of [...favorites.keys()]) if (key.endsWith(`:${message.id}`)) favorites.delete(key);
  for (const key of [...savedMessages.keys()]) if (key.endsWith(`:${message.id}`)) savedMessages.delete(key);
  if (wasPinned) await publishPinnedMessages(message.conversationId, context);
}

/** `MessageViewerMarks` de quem pergunta na mensagem. */
function viewerMarksOf(viewerId, messageId) {
  const categoryIds = new Set(
    marks
      .filter((mark) => mark.ownerId === viewerId && mark.messageId === messageId)
      .map((mark) => mark.categoryId),
  );

  return {
    favorite: favorites.has(keyOf(viewerId, messageId)),
    categories: ownCategories(viewerId)
      .filter((category) => categoryIds.has(category.id))
      .map((category) => ({ id: category.id, name: category.name })),
  };
}

function readLimit(limit) {
  if (limit === undefined || limit === null) return CHAT_CURSOR_LIMIT;

  const value = Number(limit);
  if (!Number.isInteger(value) || value < 1 || value > CHAT_MAX_PAGE_SIZE) {
    throw validationError("limit");
  }

  return value;
}

// Cursor opaco como o do mock do Chat: o limite e a posição do último item
// (data da mensagem e id); com outro `limit`, é recusado.
function decodeCursor(cursor, limit) {
  if (cursor === undefined || cursor === null) return null;

  const parts = String(cursor).split("~");
  if (parts.length !== 4 || parts[0] !== "s1" || Number(parts[1]) !== limit) {
    throw validationError("cursor");
  }

  return { createdAt: parts[2], id: parts[3] };
}

function compareDesc(a, b) {
  if (a.createdAt !== b.createdAt) return a.createdAt < b.createdAt ? 1 : -1;
  if (a.id === b.id) return 0;

  return a.id < b.id ? 1 : -1;
}

/** `SavedMessagePage` das mensagens de `messageIds`, da mais recente para a mais antiga. */
function savedPage(viewerId, messageIds, { cursor, limit }) {
  const pageLimit = readLimit(limit);
  const after = decodeCursor(cursor, pageLimit);
  const saved = messageIds
    .map((messageId) => savedMessages.get(keyOf(viewerId, messageId)))
    .filter(Boolean)
    .sort((a, b) => compareDesc(a.message, b.message));
  const remaining = after ? saved.filter((item) => compareDesc(after, item.message) < 0) : saved;
  const items = remaining.slice(0, pageLimit);
  const last = items[items.length - 1];

  return {
    items: items.map((item) => ({
      message: { ...item.message, viewerMarks: viewerMarksOf(viewerId, item.message.id) },
      conversation: item.conversation,
    })),
    nextCursor:
      remaining.length > pageLimit
        ? `s1~${pageLimit}~${last.message.createdAt}~${last.message.id}`
        : null,
    totalCount: saved.length,
  };
}

/** `listFavoriteMessages`: de todas as conversas, também das que a pessoa saiu. */
export async function listFavoriteMessages({ cursor, limit } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const prefix = `${viewerId}:`;
  const messageIds = [...favorites.keys()]
    .filter((key) => key.startsWith(prefix))
    .map((key) => key.slice(prefix.length));

  return savedPage(viewerId, messageIds, { cursor, limit });
}

/** `listCategoryMessages`. */
export async function listCategoryMessages(categoryId, { cursor, limit } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const pageLimit = readLimit(limit);
  const category = findOwnCategory(categoryId, viewerId);

  return savedPage(
    viewerId,
    marksOfCategory(category.id).map((mark) => mark.messageId),
    { cursor, limit: pageLimit },
  );
}
