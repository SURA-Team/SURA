import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { mockLatency, mockTimeoutLatency } from "../mocks/mock-latency";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import {
  buildInitialChatConversations,
  buildInitialChatMembers,
  buildInitialChatMessages,
  chatPropertyOf,
  MOCK_CHAT_CONVERSATION_IDS,
  namedPropertyOf,
  propertyChannelIdOf,
} from "../mocks/fixtures/chat-fixtures";
import {
  CHANNEL_KIND,
  CHAT_CURSOR_LIMIT,
  CHAT_ERROR_CODES,
  CHAT_MAX_PAGE_SIZE,
  CHAT_MESSAGE_MAX_LENGTH,
  CHAT_MESSAGE_PREVIEW_MAX_LENGTH,
  CHAT_MESSAGES_LIMIT,
  CHAT_PAGE_SIZE,
  CONVERSATION_TYPE,
  HISTORY_ACTION,
  MESSAGE_DELIVERY_STATUS,
  PARTICIPANT_ROLE,
  REALTIME_EVENT,
} from "./chat-types";
import {
  buildMockRealtimeEvent,
  publishMockReceiptUpdated,
  publishMockRealtimeEvent,
  registerMockRealtimeTicket,
  resetMockRealtime,
  setMockDeliveryConfirmationHandler,
} from "./realtime/realtime-client.mock";
import { plainText } from "@/features/chat/markdown";
import {
  attachMockLinkPreview,
  createMockLinkPreview,
  editMockLinkPreview,
  linkPreviewOfMessage,
  mockLinkPreviewImage,
  readLinkPreviewId,
  resetLinkPreviewMock,
} from "./link-preview.mock";
import {
  MESSAGE_CHANGE_ERROR_CODES,
  MESSAGE_CHANGE_REALTIME_EVENT,
  MESSAGE_DELETION_BY,
  MESSAGE_KIND,
} from "./message-change-types";

// Mock de cliente do Serviço de Chat (SPEC-022, ADR-021), com o comportamento
// mínimo do contrato `chat.openapi.yaml`: participação vigente, canais
// automáticos pela lotação, `viewer`, `readOnly`, paginação por cursor e os
// erros `CONVERSATION_*`. Guarda as alterações em memória: recarregar o
// aplicativo volta ao estado inicial.
//
// SPEC-024: as mensagens, com `seq` por conversa, data e hora do mock,
// idempotência por `clientMessageId`, as recusas 400, 403, 404 e 409, a marca
// de leitura (`lastReadSeq` de cada período), `lastMessage`, `lastSeq` e
// `hasUnread` nas conversas e o ticket da conexão em tempo real. Depois de
// gravar, o mock entrega `message.created` às conexões abertas dos
// participantes pelo mock da conexão em tempo real
// (`realtime/realtime-client.mock.js`).
//
// SPEC-025: os recibos de entrega e leitura por mensagem e destinatário, fora
// dos canais; `deliveryStatus` nas mensagens do próprio colaborador;
// `getMessageInfo`; `viewer.awaitingCounterpartAcceptance`; a entrega pela
// confirmação do aparelho e pelas buscas, a leitura pelo avanço da marca e o
// `receipt.updated` às conexões do autor. Detalhes na seção da SPEC-025, no fim.
//
// `context` é `{ roles, userId }` de quem pergunta; na API, o servidor o obtém
// do token. As permissões vêm do papel, pelas fixtures de permissões.

let members;
let conversations;
let participants;
let history;
let messages;
let sequence;
// SPEC-025: `${messageId}|${userId}` → `{ deliveredAt, readAt }`.
let receipts;
// SPEC-025: `${conversationId}|${userId}` de quem ainda não aceitou a conversa 1 pra 1.
let pendingRequests;
// SPEC-025: variação de `getMessageInfo` (`CHAT_MESSAGE_INFO_MOCK_SCENARIOS`).
let messageInfoScenario;

// Validade do ticket e prazo da conexão: o vencimento do access token, de no
// máximo 15 minutos (ADR-043, item 2; ADR-005).
const TICKET_TTL_MS = 60 * 1000;
const CONNECTION_TTL_MS = 15 * 60 * 1000;

/** Volta ao estado inicial das fixtures. Só para os testes automatizados. */
export function resetChatMock() {
  members = new Map(buildInitialChatMembers().map((member) => [member.id, member]));
  ({ conversations, participants, history } = buildInitialChatConversations());
  messages = [];
  sequence = 0;
  receipts = new Map();
  pendingRequests = new Set();
  messageInfoScenario = null;
  resetMockRealtime();
  setMockDeliveryConfirmationHandler(confirmMockDelivery);
  resetLinkPreviewMock();
  loadInitialMessages();
  loadInitialReceipts();

  for (const member of members.values()) syncAutomaticChannels(member, null);
}

/**
 * Numera as mensagens de exemplo por conversa, acerta a última atividade e
 * marca como lido o que cada participante já viu.
 */
function loadInitialMessages() {
  const { messages: initial, readMarks } = buildInitialChatMessages();

  for (const conversation of conversations) conversation.lastSeq = 0;

  for (const item of initial) {
    const conversation = conversationById(item.conversationId);
    conversation.lastSeq += 1;
    messages.push({ ...item, seq: conversation.lastSeq, clientMessageId: null });
    if (item.createdAt > conversation.lastActivityAt) conversation.lastActivityAt = item.createdAt;
    conversation.lastMessageAt = item.createdAt;
  }

  for (const period of participants) {
    period.lastReadSeq = conversationById(period.conversationId)?.lastSeq ?? 0;
  }
  for (const mark of readMarks) {
    const period = participants.find(
      (item) => item.conversationId === mark.conversationId && item.userId === mark.userId,
    );
    if (period) period.lastReadSeq = mark.lastReadSeq;
  }
}

function conversationById(conversationId) {
  return conversations.find((item) => item.id === conversationId);
}

const nowIso = () => new Date().toISOString();

function nextId(prefix) {
  sequence += 1;

  return `${prefix}-mock-${sequence}`;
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

function conversationNotFound() {
  return error(404, CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND, "Conversa não encontrada.");
}

function actionNotAllowed() {
  return error(
    409,
    CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
    "Esta ação não está disponível nesta conversa.",
  );
}

function userUnavailable(userIds) {
  return error(
    409,
    CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE,
    "Um ou mais colegas não estão disponíveis.",
    { unavailableUserIds: userIds },
  );
}

function successorRequired() {
  return error(
    409,
    CHAT_ERROR_CODES.CONVERSATION_OWNER_SUCCESSOR_REQUIRED,
    "Escolha o novo dono antes de sair.",
  );
}

// --- Quem pergunta e permissões -----------------------------------------------

function hasPermission(context, permission) {
  return findPermissionsByRoles(context?.roles).includes(permission);
}

function viewerIdOf(context) {
  return String(context?.userId ?? "");
}

function isActiveMember(userId) {
  return members.get(userId)?.status === "active";
}

// --- Participação -------------------------------------------------------------

function currentPeriod(conversationId, userId) {
  return participants.find(
    (item) => item.conversationId === conversationId && item.userId === userId && !item.leftAt,
  );
}

function currentPeriods(conversationId) {
  return participants.filter((item) => item.conversationId === conversationId && !item.leftAt);
}

function addHistory(
  conversationId,
  action,
  { actorId = null, subjectId = null, reason = null, occurredAt = nowIso() } = {},
) {
  history.push({
    id: nextId("hist"),
    conversationId,
    action,
    occurredAt,
    actorId,
    subjectId,
    reason,
  });
}

// Quem entra só vê dali em diante (DEC-017 q3): a marca de leitura começa no
// último `seq` da conversa.
function openPeriod(conversationId, userId, { role = PARTICIPANT_ROLE.MEMBER, canPublish = false, joinedAt = nowIso() } = {}) {
  participants.push({
    conversationId,
    userId,
    role,
    canPublish,
    joinedAt,
    leftAt: null,
    lastReadSeq: conversationById(conversationId)?.lastSeq ?? 0,
  });
}

function closePeriod(period) {
  period.leftAt = nowIso();
}

function isAutomaticChannel(conversation) {
  return (
    conversation.type === CONVERSATION_TYPE.CHANNEL &&
    conversation.channelKind !== CHANNEL_KIND.MANUAL
  );
}

function isManualChannel(conversation) {
  return (
    conversation.type === CONVERSATION_TYPE.CHANNEL &&
    conversation.channelKind === CHANNEL_KIND.MANUAL
  );
}

function propertyChannelOf(propertyId) {
  const id = propertyChannelIdOf(propertyId);
  let channel = conversations.find((item) => item.id === id);

  if (!channel) {
    const createdAt = nowIso();
    channel = {
      id,
      type: CONVERSATION_TYPE.CHANNEL,
      channelKind: CHANNEL_KIND.PROPERTY,
      propertyId,
      createdAt,
      lastActivityAt: createdAt,
      lastSeq: 0,
    };
    conversations.push(channel);
  }

  return channel;
}

/**
 * Participação nos canais automáticos pela situação e lotação do colaborador
 * (ADR-042), como a correção no acesso de `listConversations`. O canal da
 * propriedade é criado na primeira vez. `reason` nulo é a carga inicial, sem
 * histórico.
 */
function syncAutomaticChannels(member, reason = "activation") {
  const automatic = conversations.filter(isAutomaticChannel);
  const record = (conversationId, action) => {
    if (reason) addHistory(conversationId, action, { subjectId: member.id, reason });
  };

  for (const channel of automatic) {
    const period = currentPeriod(channel.id, member.id);
    const belongs =
      member.status === "active" &&
      (channel.channelKind === CHANNEL_KIND.GENERAL || channel.propertyId === member.propertyId);

    if (period && !belongs) {
      closePeriod(period);
      record(channel.id, HISTORY_ACTION.PARTICIPANT_DEPARTED);
    }
  }

  if (member.status !== "active") return;

  const wanted = [MOCK_CHAT_CONVERSATION_IDS.general];
  if (member.propertyId) wanted.push(propertyChannelOf(member.propertyId).id);

  for (const conversationId of wanted) {
    if (currentPeriod(conversationId, member.id)) continue;

    // Na carga inicial, a entrada é a criação do canal, para que o histórico
    // de exemplo fique visível a quem já participa.
    const channel = conversations.find((item) => item.id === conversationId);
    openPeriod(conversationId, member.id, { joinedAt: reason ? nowIso() : channel.createdAt });
    record(conversationId, HISTORY_ACTION.PARTICIPANT_JOINED);
  }
}

/** A conversa de que quem pergunta participa hoje; os demais casos são 404. */
function findVisibleConversation(conversationId, viewerId) {
  const id = String(conversationId ?? "").trim();
  const conversation = conversations.find((item) => item.id === id);

  if (!conversation || !currentPeriod(conversation.id, viewerId)) throw conversationNotFound();

  return conversation;
}

/**
 * Se a conversa aparece na lista de quem pergunta. A conversa 1 pra 1 aparece
 * ao colega só depois da primeira mensagem (`sendMessage`).
 */
function isListed(conversation, viewerId) {
  if (!currentPeriod(conversation.id, viewerId)) return false;
  if (conversation.type !== CONVERSATION_TYPE.DIRECT) return true;

  return conversation.createdBy === viewerId || Boolean(conversation.lastMessageAt);
}

// --- Apresentação ----------------------------------------------------------

/** `ChatProfile`: nome, cargo e propriedade, nunca telefone nem e-mail (DEC-003 q3). */
function profileOf(userId) {
  const member = members.get(userId);
  if (!member) return { id: userId, name: "Colaborador", status: "inactive" };

  const profile = { id: member.id, name: member.name, status: member.status };
  if (member.jobTitle) profile.jobTitle = { ...member.jobTitle };
  const property = member.propertyId ? namedPropertyOf(member.propertyId) : undefined;
  if (property) profile.property = property;

  return profile;
}

function counterpartIdOf(conversation, viewerId) {
  return participants.find(
    (item) => item.conversationId === conversation.id && item.userId !== viewerId,
  )?.userId;
}

function isReadOnly(conversation, viewerId) {
  if (conversation.type === CONVERSATION_TYPE.DIRECT) {
    const counterpartId = counterpartIdOf(conversation, viewerId);

    return !counterpartId || !isActiveMember(counterpartId);
  }

  if (conversation.channelKind === CHANNEL_KIND.PROPERTY) {
    return chatPropertyOf(conversation.propertyId).status === "inactive";
  }

  return false;
}

function viewerOf(conversation, period, readOnly, context) {
  const isOwner = period.role === PARTICIPANT_ROLE.OWNER;
  const canManageManual =
    isOwner || hasPermission(context, PERMISSIONS.CHAT_CHANNELS_MANAGE);
  let canPublish = true;

  if (readOnly) canPublish = false;
  else if (conversation.channelKind === CHANNEL_KIND.GENERAL) {
    canPublish = hasPermission(context, PERMISSIONS.CHAT_GENERAL_CHANNEL_PUBLISH);
  } else if (isManualChannel(conversation)) canPublish = isOwner || period.canPublish;

  return {
    role: period.role,
    canPublish,
    canManageParticipants:
      conversation.type === CONVERSATION_TYPE.GROUP
        ? isOwner
        : isManualChannel(conversation) && canManageManual,
    canLeave: conversation.type === CONVERSATION_TYPE.GROUP || isManualChannel(conversation),
    canModerateMessages: canModerateMessagesIn(conversation, period, context),
    ...awaitingAcceptanceOf(conversation, period.userId),
  };
}

/** `ConversationSummary` como o servidor devolveria a quem pergunta. */
function presentSummary(conversation, context) {
  const viewerId = viewerIdOf(context);
  const period = currentPeriod(conversation.id, viewerId);
  const readOnly = isReadOnly(conversation, viewerId);
  const summary = { id: conversation.id, type: conversation.type };

  if (conversation.channelKind) summary.channelKind = conversation.channelKind;
  if (conversation.name) summary.name = conversation.name;
  if (conversation.type === CONVERSATION_TYPE.DIRECT) {
    summary.counterpart = profileOf(counterpartIdOf(conversation, viewerId));
  }
  if (conversation.channelKind === CHANNEL_KIND.PROPERTY) {
    summary.property = chatPropertyOf(conversation.propertyId);
  }

  const lastMessage = lastVisibleMessage(conversation, period);

  return {
    ...summary,
    readOnly,
    lastActivityAt: conversation.lastActivityAt,
    viewer: viewerOf(conversation, period, readOnly, context),
    ...(lastMessage ? { lastMessage: presentPreview(lastMessage) } : {}),
    lastSeq: conversation.lastSeq ?? 0,
    hasUnread: hasUnreadFor(conversation, period),
  };
}

/** As mensagens do período vigente de quem pergunta (DEC-017 q3), por `seq`. */
function visibleMessages(conversation, period) {
  return messages
    .filter((item) => item.conversationId === conversation.id && item.createdAt >= period.joinedAt)
    .sort((a, b) => a.seq - b.seq);
}

function lastVisibleMessage(conversation, period) {
  const visible = visibleMessages(conversation, period);

  return visible[visible.length - 1];
}

function hasUnreadFor(conversation, period) {
  const last = lastVisibleMessage(conversation, period);

  return Boolean(last) && last.seq > (period.lastReadSeq ?? 0);
}

/**
 * `MessagePreview`: o começo do texto sem a marcação, até 200 pontos de
 * código. Como no servidor, a limpeza vem antes do corte (SPEC-032, cenário 1.7).
 */
function presentPreview(message) {
  return {
    id: message.id,
    seq: message.seq,
    authorId: message.authorId,
    authorName: profileOf(message.authorId).name,
    kind: message.kind ?? MESSAGE_KIND.TEXT,
    ...(message.deletion
      ? { deletion: message.deletion }
      : {
          body: Array.from(plainText(message.body)).slice(0, CHAT_MESSAGE_PREVIEW_MAX_LENGTH).join(""),
        }),
    createdAt: message.createdAt,
  };
}

/** `Message`. `clientMessageId` só para o autor. */
function presentMessage(message, viewerId) {
  // SPEC-031: a excluída sai só com a lista fechada de campos do aviso.
  if (message.deletion) return presentDeletedMessage(message, viewerId);

  const presented = {
    id: message.id,
    conversationId: message.conversationId,
    seq: message.seq,
    author: profileOf(message.authorId),
    body: message.body,
    createdAt: message.createdAt,
  };

  if (message.clientMessageId && message.authorId === viewerId) {
    presented.clientMessageId = message.clientMessageId;
  }

  // SPEC-032: a prévia ligada no envio (`Message.linkPreview`).
  const linkPreview = linkPreviewOfMessage(message.linkPreviewId);
  if (linkPreview) presented.linkPreview = linkPreview;

  // SPEC-025: o status só para o autor, fora dos canais.
  const deliveryStatus = deliveryStatusFor(message, viewerId);
  if (deliveryStatus) Object.assign(presented, { deliveryStatus }, readCountsOf(message));

  return withMessageChangeFields(presented, message, viewerId);
}

/** `Conversation`: o resumo mais `createdAt`, `participantsCount` e `owner`. */
function presentConversation(conversation, context) {
  const current = currentPeriods(conversation.id);
  const owner = current.find((item) => item.role === PARTICIPANT_ROLE.OWNER);
  const detail = {
    ...presentSummary(conversation, context),
    createdAt: conversation.createdAt,
    participantsCount: current.length,
  };

  if (owner) detail.owner = profileOf(owner.userId);

  return detail;
}

function presentParticipant(period, conversation) {
  let canPublish = !isReadOnly(conversation, period.userId);

  if (canPublish && conversation.channelKind === CHANNEL_KIND.GENERAL) {
    // Só as contas de teste têm papéis no mock; os demais colegas não publicam.
    const roles = members.get(period.userId)?.roles ?? [];
    canPublish =
      roles.length > 0 &&
      hasPermission({ roles }, PERMISSIONS.CHAT_GENERAL_CHANNEL_PUBLISH);
  } else if (canPublish && isManualChannel(conversation)) {
    canPublish = period.role === PARTICIPANT_ROLE.OWNER || period.canPublish;
  }

  return {
    profile: profileOf(period.userId),
    role: period.role,
    canPublish,
    joinedAt: period.joinedAt,
  };
}

function presentHistoryItem(item) {
  const result = { id: item.id, action: item.action, occurredAt: item.occurredAt };

  if (item.actorId) result.actor = profileOf(item.actorId);
  if (item.subjectId) result.subject = profileOf(item.subjectId);
  if (item.reason) result.reason = item.reason;

  return result;
}

// --- Paginação ----------------------------------------------------------------

function readLimit(limit) {
  if (limit === undefined || limit === null) return CHAT_CURSOR_LIMIT;

  const value = Number(limit);
  if (!Number.isInteger(value) || value < 1 || value > CHAT_MAX_PAGE_SIZE) {
    throw validationError("limit");
  }

  return value;
}

function readPageSize(pageSize) {
  if (pageSize === undefined || pageSize === null) return CHAT_PAGE_SIZE;

  const value = Number(pageSize);
  if (!Number.isInteger(value) || value < 1 || value > CHAT_MAX_PAGE_SIZE) {
    throw validationError("pageSize");
  }

  return value;
}

function readPage(page) {
  if (page === undefined || page === null) return 1;

  const value = Number(page);
  if (!Number.isInteger(value) || value < 1) throw validationError("page");

  return value;
}

// O cursor é opaco para o aplicativo. Aqui ele leva o limite e a posição do
// último item entregue (data e id), para que inclusões no topo não repitam nem
// pulem itens; com outro `limit`, é recusado, como no contrato.
function encodeCursor(limit, sortKey, id) {
  return `c1~${limit}~${sortKey}~${id}`;
}

function decodeCursor(cursor, limit) {
  if (cursor === undefined || cursor === null) return null;

  const parts = String(cursor).split("~");
  if (parts.length !== 4 || parts[0] !== "c1" || Number(parts[1]) !== limit) {
    throw validationError("cursor");
  }

  return { sortKey: parts[2], id: parts[3] };
}

function compareText(a, b) {
  if (a === b) return 0;

  return a < b ? -1 : 1;
}

/** Itens do mais recente ao mais antigo, por `sortKey` e `id` decrescentes. */
function paginateByCursor(items, sortKeyOf, { cursor, limit }) {
  const pageLimit = readLimit(limit);
  const after = decodeCursor(cursor, pageLimit);
  const positionOf = (item) => ({ sortKey: sortKeyOf(item), id: String(item.id) });
  const compareDesc = (a, b) =>
    compareText(b.sortKey, a.sortKey) || compareText(b.id, a.id);
  const sorted = [...items].sort((a, b) => compareDesc(positionOf(a), positionOf(b)));
  const remaining = after
    ? sorted.filter((item) => compareDesc(after, positionOf(item)) < 0)
    : sorted;
  const pageItems = remaining.slice(0, pageLimit);
  const last = pageItems[pageItems.length - 1];

  return {
    items: pageItems,
    nextCursor:
      remaining.length > pageLimit ? encodeCursor(pageLimit, sortKeyOf(last), last.id) : null,
  };
}

function paginateByPage(items, { page, pageSize }) {
  const size = readPageSize(pageSize);
  const requested = readPage(page);
  const totalItems = items.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / size));
  const safePage = Math.min(requested, totalPages);
  const start = (safePage - 1) * size;

  return {
    items: items.slice(start, start + size),
    pagination: { page: safePage, pageSize: size, totalItems, totalPages },
  };
}

// --- Validação de entrada -------------------------------------------------------

function readName(name) {
  if (typeof name !== "string") throw validationError("name");

  const trimmed = name.trim();
  if (trimmed.length < 1 || trimmed.length > 80) throw validationError("name");

  return trimmed;
}

function readIds(ids, field, { min = 1 } = {}) {
  if (!Array.isArray(ids) || ids.length < min || ids.length > CHAT_MAX_PAGE_SIZE) {
    throw validationError(field);
  }

  const valid = ids.every(
    (id) => typeof id === "string" && id.trim().length >= 1 && id.length <= 64,
  );
  if (!valid || new Set(ids).size !== ids.length) throw validationError(field);

  return ids;
}

function requireActiveViewer(viewerId) {
  if (!isActiveMember(viewerId)) throw actionNotAllowed();
}

function requireAvailable(userIds) {
  const unavailable = userIds.filter((id) => !isActiveMember(id));
  if (unavailable.length > 0) throw userUnavailable(unavailable);
}

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

const collator = new Intl.Collator("pt-BR");

// --- Operações do contrato ------------------------------------------------------

/** `listConversations`. Quem ainda não está ativo recebe a lista vazia. */
export async function listConversations({ cursor, limit } = {}, context = {}) {
  await mockLatency();
  const pageLimit = readLimit(limit);
  const viewerId = viewerIdOf(context);
  const viewer = members.get(viewerId);

  if (!viewer || viewer.status !== "active") {
    decodeCursor(cursor, pageLimit);
    return { items: [], nextCursor: null };
  }

  // Correção da participação no acesso, se o aviso da lotação não chegou.
  syncAutomaticChannels(viewer);

  const page = paginateByCursor(
    conversations.filter((conversation) => isListed(conversation, viewerId)),
    (conversation) => conversation.lastActivityAt,
    { cursor, limit: pageLimit },
  );
  // SPEC-025 (decisão D2): a lista conta como entrega até o `lastSeq`.
  for (const conversation of page.items) recordImplicitDelivery(conversation, viewerId);

  return {
    items: page.items.map((conversation) => presentSummary(conversation, context)),
    nextCursor: page.nextCursor,
  };
}

/** `getConversation`. */
export async function getConversation(conversationId, context = {}) {
  await mockLatency();

  const conversation = findVisibleConversation(conversationId, viewerIdOf(context));
  // SPEC-025 (decisão D2): abrir a conversa conta como entrega até o `lastSeq`.
  recordImplicitDelivery(conversation, viewerIdOf(context));

  return presentConversation(conversation, context);
}

/** `openDirectConversation`: no máximo uma conversa por par de colaboradores. */
export async function openDirectConversation({ userId } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);

  if (typeof userId !== "string" || !userId.trim() || userId.length > 64) {
    throw validationError("userId");
  }
  if (userId === viewerId) throw validationError("userId");
  requireActiveViewer(viewerId);

  const existing = conversations.find(
    (conversation) =>
      conversation.type === CONVERSATION_TYPE.DIRECT &&
      currentPeriod(conversation.id, viewerId) &&
      currentPeriod(conversation.id, userId),
  );
  if (existing) return presentConversation(existing, context);

  requireAvailable([userId]);

  const createdAt = nowIso();
  const conversation = {
    id: nextId("conv-direct"),
    type: CONVERSATION_TYPE.DIRECT,
    createdBy: viewerId,
    createdAt,
    lastActivityAt: createdAt,
    lastMessageAt: null,
  };
  conversations.push(conversation);
  conversation.lastSeq = 0;
  openPeriod(conversation.id, viewerId, { joinedAt: createdAt });
  openPeriod(conversation.id, userId, { joinedAt: createdAt });

  return presentConversation(conversation, context);
}

function createOwnedConversation({ name, participantIds, publisherIds = [] }, context, kind) {
  const viewerId = viewerIdOf(context);
  const conversationName = readName(name);
  const ids = readIds(participantIds, "participantIds");
  const publishers = kind === CHANNEL_KIND.MANUAL ? readIds(publisherIds ?? [], "publisherIds", { min: 0 }) : [];

  if (publishers.some((id) => !ids.includes(id))) throw validationError("publisherIds");

  const others = ids.filter((id) => id !== viewerId);
  if (others.length === 0) throw validationError("participantIds");

  requireActiveViewer(viewerId);
  requireAvailable(others);

  const createdAt = nowIso();
  const isChannel = kind === CHANNEL_KIND.MANUAL;
  const conversation = {
    id: nextId(isChannel ? "conv-channel" : "conv-group"),
    type: isChannel ? CONVERSATION_TYPE.CHANNEL : CONVERSATION_TYPE.GROUP,
    ...(isChannel ? { channelKind: CHANNEL_KIND.MANUAL } : {}),
    name: conversationName,
    createdBy: viewerId,
    createdAt,
    lastActivityAt: createdAt,
    lastSeq: 0,
  };
  conversations.push(conversation);
  openPeriod(conversation.id, viewerId, {
    role: PARTICIPANT_ROLE.OWNER,
    canPublish: isChannel,
    joinedAt: createdAt,
  });
  for (const id of others) {
    openPeriod(conversation.id, id, { canPublish: publishers.includes(id), joinedAt: createdAt });
  }
  addHistory(conversation.id, HISTORY_ACTION.CONVERSATION_CREATED, {
    actorId: viewerId,
    occurredAt: createdAt,
  });
  // Como o chat-api (DEC-027 q6): um `participantAdded` por participante inicial, todos no
  // mesmo instante, logo depois da criação, para o aviso "Você adicionou…" (CHAT 22.10).
  const addedAt = new Date(Date.parse(createdAt) + 1).toISOString();
  for (const id of others) {
    addHistory(conversation.id, HISTORY_ACTION.PARTICIPANT_ADDED, {
      actorId: viewerId,
      subjectId: id,
      occurredAt: addedAt,
    });
  }

  return presentConversation(conversation, context);
}

/** `createGroup`: quem cria é o dono e não precisa constar de `participantIds`. */
export async function createGroup(input = {}, context = {}) {
  await mockLatency();

  return createOwnedConversation(input, context, null);
}

/** `createChannel`: exige `chat.channels.create`. */
export async function createChannel(input = {}, context = {}) {
  await mockLatency();
  if (!hasPermission(context, PERMISSIONS.CHAT_CHANNELS_CREATE)) {
    throw forbidden(PERMISSIONS.CHAT_CHANNELS_CREATE);
  }

  return createOwnedConversation(input, context, CHANNEL_KIND.MANUAL);
}

/** `listConversationParticipants`: o dono primeiro; os demais pela entrada. */
export async function listConversationParticipants(
  conversationId,
  { page, pageSize } = {},
  context = {},
) {
  await mockLatency();
  const conversation = findVisibleConversation(conversationId, viewerIdOf(context));
  const ordered = [...currentPeriods(conversation.id)].sort(
    (a, b) =>
      Number(b.role === PARTICIPANT_ROLE.OWNER) - Number(a.role === PARTICIPANT_ROLE.OWNER) ||
      a.joinedAt.localeCompare(b.joinedAt) ||
      collator.compare(profileOf(a.userId).name, profileOf(b.userId).name),
  );
  const result = paginateByPage(ordered, { page, pageSize });

  return {
    items: result.items.map((period) => presentParticipant(period, conversation)),
    pagination: result.pagination,
  };
}

/**
 * Quem pode gerenciar os participantes: o dono do grupo (senão 409) ou o dono
 * do canal manual e quem tem `chat.channels.manage` (senão 403). Conversa 1
 * pra 1 e canal automático: 409.
 */
function requireManager(conversation, context) {
  const viewerId = viewerIdOf(context);
  const isOwner = currentPeriod(conversation.id, viewerId)?.role === PARTICIPANT_ROLE.OWNER;

  if (conversation.type === CONVERSATION_TYPE.GROUP) {
    if (!isOwner) throw actionNotAllowed();
    return;
  }
  if (!isManualChannel(conversation)) throw actionNotAllowed();
  if (!isOwner && !hasPermission(context, PERMISSIONS.CHAT_CHANNELS_MANAGE)) {
    throw forbidden(PERMISSIONS.CHAT_CHANNELS_MANAGE);
  }
}

/** `addConversationParticipants`: quem já participa é ignorado, sem erro. */
export async function addConversationParticipants(
  conversationId,
  { userIds, canPublish } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);
  const ids = readIds(userIds, "userIds");

  if (canPublish !== undefined && typeof canPublish !== "boolean") {
    throw validationError("canPublish");
  }
  requireManager(conversation, context);
  if (conversation.type === CONVERSATION_TYPE.GROUP && canPublish !== undefined) {
    throw validationError("canPublish");
  }
  requireAvailable(ids);

  for (const id of ids) {
    if (currentPeriod(conversation.id, id)) continue;

    openPeriod(conversation.id, id, { canPublish: Boolean(canPublish) });
    addHistory(conversation.id, HISTORY_ACTION.PARTICIPANT_ADDED, {
      actorId: viewerId,
      subjectId: id,
    });
  }

  return null;
}

/** `updateConversationParticipant`: publicação no canal manual. */
export async function updateConversationParticipant(
  conversationId,
  userId,
  { canPublish } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);

  if (typeof canPublish !== "boolean") throw validationError("canPublish");
  if (!isManualChannel(conversation)) throw actionNotAllowed();
  requireManager(conversation, context);

  const period = currentPeriod(conversation.id, userId);
  if (period?.role === PARTICIPANT_ROLE.OWNER) throw actionNotAllowed();
  if (!period) throw userUnavailable([userId]);
  if (period.canPublish === canPublish) return null;

  period.canPublish = canPublish;
  addHistory(
    conversation.id,
    canPublish ? HISTORY_ACTION.PUBLISHER_GRANTED : HISTORY_ACTION.PUBLISHER_REVOKED,
    { actorId: viewerId, subjectId: userId },
  );

  return null;
}

/** `removeConversationParticipant`: remover quem não participa não muda nada. */
export async function removeConversationParticipant(conversationId, userId, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);

  requireManager(conversation, context);
  if (userId === viewerId) throw actionNotAllowed();

  const period = currentPeriod(conversation.id, userId);
  if (!period) return null;
  if (period.role === PARTICIPANT_ROLE.OWNER) throw actionNotAllowed();

  closePeriod(period);
  addHistory(conversation.id, HISTORY_ACTION.PARTICIPANT_REMOVED, {
    actorId: viewerId,
    subjectId: userId,
  });

  return null;
}

/** `leaveConversation`: o dono indica o sucessor enquanto restarem outros. */
export async function leaveConversation(conversationId, { newOwnerId } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);

  if (newOwnerId !== undefined && (typeof newOwnerId !== "string" || !newOwnerId.trim())) {
    throw validationError("newOwnerId");
  }
  if (conversation.type !== CONVERSATION_TYPE.GROUP && !isManualChannel(conversation)) {
    throw actionNotAllowed();
  }

  const period = currentPeriod(conversation.id, viewerId);
  const others = currentPeriods(conversation.id).filter((item) => item.userId !== viewerId);
  let successor = null;

  if (period.role === PARTICIPANT_ROLE.OWNER && others.length > 0) {
    successor = others.find((item) => item.userId === newOwnerId);
    if (!successor) throw successorRequired();
  }

  closePeriod(period);
  addHistory(conversation.id, HISTORY_ACTION.PARTICIPANT_LEFT, { subjectId: viewerId });

  if (successor) {
    successor.role = PARTICIPANT_ROLE.OWNER;
    if (isManualChannel(conversation)) successor.canPublish = true;
    addHistory(conversation.id, HISTORY_ACTION.OWNER_CHANGED, {
      subjectId: successor.userId,
      reason: "ownerLeft",
    });
  }

  return null;
}

/** `listConversationHistory`: só o que ocorreu nos períodos de quem consulta (DEC-017 q3). */
export async function listConversationHistory(
  conversationId,
  { cursor, limit } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);
  const periods = participants.filter(
    (item) => item.conversationId === conversation.id && item.userId === viewerId,
  );
  const visible = history.filter(
    (item) =>
      item.conversationId === conversation.id &&
      periods.some(
        (period) =>
          item.occurredAt >= period.joinedAt && (!period.leftAt || item.occurredAt <= period.leftAt),
      ),
  );
  const page = paginateByCursor(visible, (item) => item.occurredAt, { cursor, limit });

  return { items: page.items.map(presentHistoryItem), nextCursor: page.nextCursor };
}

// --- Mensagens (SPEC-024) -------------------------------------------------------

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const ALLOWED_CONTROL_CHARACTERS = "\n\r\t";

function messageClientIdConflict() {
  return error(
    409,
    CHAT_ERROR_CODES.MESSAGE_CLIENT_ID_CONFLICT,
    "Este identificador já foi usado em outra mensagem.",
  );
}

/** Caractere de controle (categoria Unicode `Cc`) além de quebra de linha e tabulação. */
function hasForbiddenControlCharacter(body) {
  return Array.from(body).some((char) => {
    const code = char.codePointAt(0);
    const isControl = code <= 0x1f || (code >= 0x7f && code <= 0x9f);

    return isControl && !ALLOWED_CONTROL_CHARACTERS.includes(char);
  });
}

function readBody(body) {
  if (typeof body !== "string") throw validationError("body");

  const length = Array.from(body).length;
  if (length < 1 || length > CHAT_MESSAGE_MAX_LENGTH) throw validationError("body");
  if (!body.trim() || hasForbiddenControlCharacter(body)) throw validationError("body");

  return body;
}

function readClientMessageId(clientMessageId) {
  if (typeof clientMessageId !== "string" || !UUID_PATTERN.test(clientMessageId)) {
    throw validationError("clientMessageId");
  }

  return clientMessageId;
}

function readSeq(value, field) {
  if (!Number.isInteger(value) || value < 0) throw validationError(field);

  return value;
}

function readMessagesLimit(limit) {
  if (limit === undefined || limit === null) return CHAT_MESSAGES_LIMIT;
  const parsed = Number(limit);
  if (!Number.isInteger(parsed) || parsed < 1 || parsed > CHAT_MAX_PAGE_SIZE) {
    throw validationError("limit");
  }

  return parsed;
}

/** A regra de `viewer.canPublish`, aplicada no envio (contrato, `sendMessage`). */
function requireCanSend(conversation, period, viewerId, context) {
  if (
    conversation.channelKind === CHANNEL_KIND.GENERAL &&
    !hasPermission(context, PERMISSIONS.CHAT_GENERAL_CHANNEL_PUBLISH)
  ) {
    throw forbidden(PERMISSIONS.CHAT_GENERAL_CHANNEL_PUBLISH);
  }

  requireActiveViewer(viewerId);

  const readOnly = isReadOnly(conversation, viewerId);
  if (!viewerOf(conversation, period, readOnly, context).canPublish) throw actionNotAllowed();
}

/** Entrega `message.created` às conexões abertas dos participantes de hoje. */
function publishMessageCreated(message) {
  const recipients = currentPeriods(message.conversationId).map((period) => period.userId);

  publishMockRealtimeEvent(recipients, (userId) =>
    buildMockRealtimeEvent(REALTIME_EVENT.MESSAGE_CREATED, {
      message: presentMessage(message, userId),
    }),
  );
}

function writeMessage(conversation, authorId, body, clientMessageId, linkPreviewId = null) {
  const createdAt = nowIso();
  conversation.lastSeq = (conversation.lastSeq ?? 0) + 1;

  const message = {
    id: nextId("msg"),
    conversationId: conversation.id,
    seq: conversation.lastSeq,
    authorId,
    body,
    createdAt,
    clientMessageId,
  };
  messages.push(message);
  // SPEC-032: a prévia que não confere é ignorada, e a mensagem sai sem ela.
  message.linkPreviewId = attachMockLinkPreview(linkPreviewId, { messageId: message.id, authorId, body });
  conversation.lastActivityAt = createdAt;
  conversation.lastMessageAt = createdAt;

  // A própria mensagem enviada já conta como lida (contrato, `markConversationRead`).
  const period = currentPeriod(conversation.id, authorId);
  const previousReadSeq = period?.lastReadSeq ?? 0;
  if (period) period.lastReadSeq = Math.max(period.lastReadSeq ?? 0, message.seq);

  publishMessageCreated(message);
  // SPEC-025: o avanço da marca do autor lê as mensagens dos outros no intervalo.
  if (period) recordRead(conversation, authorId, previousReadSeq, period.lastReadSeq);

  return message;
}

/**
 * `sendMessage`. Uma gravação por `clientMessageId` do autor: o mesmo valor com
 * o mesmo texto e conversa devolve a mensagem já gravada (HTTP 200 na API);
 * com texto ou conversa diferente, HTTP 409 `MESSAGE_CLIENT_ID_CONFLICT`.
 */
export async function sendMessage(
  conversationId,
  { clientMessageId, body, linkPreviewId } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const id = readClientMessageId(clientMessageId);
  const text = readBody(body);
  const previewId = readLinkPreviewId(linkPreviewId);
  const conversation = findVisibleConversation(conversationId, viewerId);

  const existing = messages.find(
    (item) => item.authorId === viewerId && item.clientMessageId === id,
  );
  if (existing) {
    if (existing.conversationId !== conversation.id || existing.body !== text) {
      throw messageClientIdConflict();
    }

    return presentMessage(existing, viewerId);
  }

  const period = currentPeriod(conversation.id, viewerId);
  requireCanSend(conversation, period, viewerId, context);

  return presentMessage(writeMessage(conversation, viewerId, text, id, previewId), viewerId);
}

/**
 * `createLinkPreview` (SPEC-032): `ready` para `exemplo.com.br`, `unavailable`
 * para os demais, sem buscar página nenhuma. Colaborador não ativo no Chat:
 * HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED`.
 */
export async function createLinkPreview(input = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  requireActiveViewer(viewerId);

  return createMockLinkPreview(input, viewerId);
}

/**
 * `getLinkPreviewImage` (SPEC-032): a imagem de exemplo local. A da mensagem
 * só para quem a vê no período vigente (DEC-017 q3).
 */
export async function loadLinkPreviewImage(linkPreviewId, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);

  return mockLinkPreviewImage(linkPreviewId, viewerId, (messageId) => {
    const message = messages.find((item) => item.id === messageId);
    const period = message && currentPeriod(message.conversationId, viewerId);

    return Boolean(period) && message.createdAt >= period.joinedAt;
  });
}

/**
 * `listConversationMessages`: só o período vigente (DEC-017 q3), em ordem
 * crescente de `seq`. Sem `afterSeq`, as mais recentes; com ele, as primeiras
 * depois dele.
 */
export async function listConversationMessages(
  conversationId,
  { afterSeq, limit } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const pageLimit = readMessagesLimit(limit);
  const after =
    afterSeq === undefined || afterSeq === null ? null : readSeq(Number(afterSeq), "afterSeq");
  const conversation = findVisibleConversation(conversationId, viewerId);
  const visible = visibleMessages(conversation, currentPeriod(conversation.id, viewerId));

  if (after === null) {
    const items = visible.slice(-pageLimit);
    // SPEC-025: a busca conta como entrega até o maior `seq` devolvido.
    recordImplicitDelivery(conversation, viewerId, items[items.length - 1]?.seq ?? 0);

    return {
      items: items.map((item) => presentMessage(item, viewerId)),
      hasMore: visible.length > items.length,
    };
  }

  const following = visible.filter((item) => item.seq > after);
  const items = following.slice(0, pageLimit);
  recordImplicitDelivery(conversation, viewerId, items[items.length - 1]?.seq ?? 0);

  return {
    items: items.map((item) => presentMessage(item, viewerId)),
    hasMore: following.length > items.length,
  };
}

/** `markConversationRead`: a marca só avança e fica limitada ao último `seq`. */
export async function markConversationRead(conversationId, { lastReadSeq } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const seq = readSeq(lastReadSeq, "lastReadSeq");
  const conversation = findVisibleConversation(conversationId, viewerId);
  const period = currentPeriod(conversation.id, viewerId);
  const capped = Math.min(seq, conversation.lastSeq ?? 0);
  const previousReadSeq = period.lastReadSeq ?? 0;

  if (capped > previousReadSeq) {
    period.lastReadSeq = capped;
    // SPEC-025: a leitura das mensagens entre a marca anterior e a nova.
    recordRead(conversation, viewerId, previousReadSeq, capped);
  }

  return null;
}

/**
 * `createRealtimeTicket`. O ticket vale 60 segundos e um uso só, e a conexão
 * vence com o access token (`connectionExpiresAt`).
 */
export async function createRealtimeTicket(context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  requireActiveViewer(viewerId);

  const now = Date.now();
  const ticket = nextId("ticket");
  const expiresAt = new Date(now + TICKET_TTL_MS).toISOString();
  const connectionExpiresAt = new Date(now + CONNECTION_TTL_MS).toISOString();

  registerMockRealtimeTicket(ticket, { userId: viewerId, expiresAt, connectionExpiresAt });

  return {
    ticket,
    url: `mock://chat/api/v1/chat/realtime?ticket=${encodeURIComponent(ticket)}`,
    expiresAt,
    connectionExpiresAt,
  };
}

/**
 * Grava uma mensagem de um colega, como se viesse de outro aparelho, e a
 * entrega em tempo real. Só para os testes automatizados.
 */
export function simulateIncomingMessage(conversationId, authorId, body) {
  const conversation = conversationById(conversationId);
  if (!conversation || !currentPeriod(conversationId, authorId)) {
    throw new Error(`${authorId} não participa de ${conversationId}.`);
  }

  return presentMessage(writeMessage(conversation, authorId, body, null), authorId);
}

/** `searchChatDirectory`: colegas ativos, pelo nome, sem o próprio colaborador. */
export async function searchChatDirectory({ search, page, pageSize } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const term = typeof search === "string" ? search.trim() : "";

  if (term && (term.length < 2 || term.length > 100)) throw validationError("search");

  const normalizedTerm = normalizeSearchValue(term);
  const matches = [...members.values()]
    .filter((member) => member.status === "active" && member.id !== viewerId)
    .filter((member) => !normalizedTerm || normalizeSearchValue(member.name).includes(normalizedTerm))
    .sort((a, b) => collator.compare(a.name, b.name));
  const result = paginateByPage(matches, { page, pageSize });

  return { items: result.items.map((member) => profileOf(member.id)), pagination: result.pagination };
}

// --- SPEC-031: edição e exclusão de mensagens -------------------------------------
//
// `editMessage` e `deleteMessage` com as recusas do contrato, `kind`, `editedAt`,
// `editableUntil` (só ao autor) e o aviso da excluída por lista fechada de
// campos (pesquisa, R1), `viewer.canModerateMessages` e o evento
// `message.updated` aos participantes que entraram até o envio (N10). A
// mensagem já excluída segue a D-031-1 (Tech Lead, 2026-12-14): editar
// responde 404 `MESSAGE_NOT_FOUND`, e excluir de novo responde com o aviso.

// Prazo do autor: 15 minutos do envio (DEC-004 q1), o padrão de
// `CHAT_MESSAGE_EDIT_WINDOW_SECONDS` no servidor. O relógio é o do mock, o
// "servidor" aqui.
const MESSAGE_EDIT_WINDOW_MS = 15 * 60 * 1000;

function editableUntilOf(message) {
  return new Date(Date.parse(message.createdAt) + MESSAGE_EDIT_WINDOW_MS).toISOString();
}

function isWithinEditWindow(message) {
  return Date.now() <= Date.parse(editableUntilOf(message));
}

function messageNotFound() {
  return error(404, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND, "Mensagem não encontrada.");
}

function messageWindowExpired() {
  return error(
    409,
    MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED,
    "O prazo para alterar esta mensagem terminou.",
  );
}

/**
 * `viewer.canModerateMessages`: em grupos e canais, o dono vigente do grupo ou
 * do canal manual, ou quem tem `chat.messages.moderate`; nunca na 1 pra 1
 * (DEC-004 q4; ADR-063, itens 1 e 2).
 */
function canModerateMessagesIn(conversation, period, context) {
  if (conversation.type === CONVERSATION_TYPE.DIRECT) return false;
  if (hasPermission(context, PERMISSIONS.CHAT_MESSAGES_MODERATE)) return true;

  const hasOwner = conversation.type === CONVERSATION_TYPE.GROUP || isManualChannel(conversation);

  return hasOwner && period?.role === PARTICIPANT_ROLE.OWNER;
}

/** `kind`, `editedAt` e, ao autor, `editableUntil` na mensagem não excluída. */
function withMessageChangeFields(presented, message, viewerId) {
  const result = { ...presented, kind: message.kind ?? MESSAGE_KIND.TEXT };

  if (message.editedAt) result.editedAt = message.editedAt;
  if (message.authorId === viewerId) result.editableUntil = editableUntilOf(message);

  return result;
}

/** A excluída: só `id`, `conversationId`, `seq`, `author`, `kind`, `createdAt`, `deletion` e, ao autor, `clientMessageId`. */
function presentDeletedMessage(message, viewerId) {
  const presented = {
    id: message.id,
    conversationId: message.conversationId,
    seq: message.seq,
    author: profileOf(message.authorId),
    kind: message.kind ?? MESSAGE_KIND.TEXT,
    createdAt: message.createdAt,
    deletion: { ...message.deletion },
  };

  if (message.clientMessageId && message.authorId === viewerId) {
    presented.clientMessageId = message.clientMessageId;
  }

  return presented;
}

/** A mensagem do período vigente de quem pergunta (DEC-017 q3), ou HTTP 404. */
function findVisibleMessage(conversation, period, messageId) {
  const message = messages.find(
    (item) =>
      item.id === messageId &&
      item.conversationId === conversation.id &&
      item.createdAt >= period.joinedAt,
  );
  if (!message) throw messageNotFound();

  return message;
}

/** Entrega `message.updated` aos participantes de hoje que entraram até o envio (N10). */
function publishMessageUpdated(message) {
  const recipients = currentPeriods(message.conversationId)
    .filter((period) => period.joinedAt <= message.createdAt)
    .map((period) => period.userId);

  publishMockRealtimeEvent(recipients, (userId) => {
    // SPEC-025: como no Serviço de Chat, o evento não traz `deliveryStatus`
    // nem as contagens do grupo (DEC-085 q1).
    const {
      deliveryStatus: _omitted,
      readCount: _readCount,
      recipientsCount: _recipientsCount,
      ...presented
    } = presentMessage(message, userId);

    return buildMockRealtimeEvent(MESSAGE_CHANGE_REALTIME_EVENT.MESSAGE_UPDATED, { message: presented });
  });
}

/**
 * `editMessage`: só o autor, com `viewer.canPublish`, na mensagem não excluída
 * (a excluída responde 404 `MESSAGE_NOT_FOUND`, D-031-1) e até `editableUntil`. O mesmo texto devolve a mensagem como está, sem
 * evento (N8).
 */
export async function editMessage(conversationId, messageId, input = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const text = readBody(input.body);
  // SPEC-032 (N12): ausente é diferente de `null`.
  const previewChoice = "linkPreviewId" in input ? input.linkPreviewId : undefined;
  if (previewChoice !== undefined && previewChoice !== null) readLinkPreviewId(previewChoice);
  const conversation = findVisibleConversation(conversationId, viewerId);
  const period = currentPeriod(conversation.id, viewerId);
  const message = findVisibleMessage(conversation, period, messageId);
  // A excluída não é editada: o colaborador não a vê mais (D-031-1).
  if (message.deletion) throw messageNotFound();

  requireCanSend(conversation, period, viewerId, context);
  if (message.authorId !== viewerId) throw actionNotAllowed();
  if (!isWithinEditWindow(message)) throw messageWindowExpired();
  if (message.body === text) return presentMessage(message, viewerId);

  message.body = text;
  message.editedAt = nowIso();
  message.linkPreviewId = editMockLinkPreview(message.linkPreviewId, previewChoice, {
    messageId: message.id,
    authorId: viewerId,
    body: text,
  });
  publishMessageUpdated(message);

  return presentMessage(message, viewerId);
}

/**
 * `deleteMessage`: a própria mensagem até `editableUntil`, sem exigir
 * `canPublish` (N3); a de outra pessoa, em grupo ou canal, com
 * `viewer.canModerateMessages`, a qualquer tempo. A já excluída devolve o
 * aviso como está, sem evento.
 */
export async function deleteMessage(conversationId, messageId, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);
  const period = currentPeriod(conversation.id, viewerId);
  const message = findVisibleMessage(conversation, period, messageId);

  if (message.deletion) return presentMessage(message, viewerId);

  let by = MESSAGE_DELETION_BY.AUTHOR;
  if (message.authorId === viewerId) {
    if (!isWithinEditWindow(message)) throw messageWindowExpired();
  } else {
    if (conversation.type === CONVERSATION_TYPE.DIRECT) throw actionNotAllowed();
    if (!canModerateMessagesIn(conversation, period, context)) {
      throw forbidden(PERMISSIONS.CHAT_MESSAGES_MODERATE);
    }
    by = MESSAGE_DELETION_BY.MODERATION;
  }

  // Exclusão lógica: o texto continua guardado e nunca é devolvido (ADR-059, item 5).
  message.deletion = { by, deletedAt: nowIso() };
  message.deletedByUserId = viewerId;
  publishMessageUpdated(message);

  return presentMessage(message, viewerId);
}

// --- SPEC-025: status de envio, entrega e leitura -----------------------------------
//
// Recibos por mensagem e destinatário, só na conversa 1 pra 1 e no grupo
// (DEC-006 q1), para mensagens de outro autor que quem recebe vê no período
// vigente (data-model.md, "Gravação dos recibos"). O status resumido conta só
// os participantes do envio que continuam (DEC-053 q1; decisão D7). Enquanto
// quem recebe não aceitou a conversa 1 pra 1, a leitura não é gravada (DEC-015
// q6; decisão D4), e o aceite grava a leitura do que já estava lido.

/** Variações de `getMessageInfo`: `"slow"` (demora, CHAT 25.06) e `"error"` (HTTP 503). */
export const CHAT_MESSAGE_INFO_MOCK_SCENARIOS = Object.freeze({ SLOW: "slow", ERROR: "error" });

/** Liga uma variação de `getMessageInfo` até o próximo `resetChatMock`; `null` desliga. */
export function setChatMessageInfoMockScenario(value) {
  messageInfoScenario = value;
}

function receiptKey(messageId, userId) {
  return `${messageId}|${userId}`;
}

function hasReceipts(conversation) {
  return Boolean(conversation) && conversation.type !== CONVERSATION_TYPE.CHANNEL;
}

function isPendingRequest(conversationId, userId) {
  return pendingRequests.has(`${conversationId}|${userId}`);
}

/** `viewer.awaitingCounterpartAcceptance`, só na conversa 1 pra 1 (decisão D10). */
function awaitingAcceptanceOf(conversation, viewerId) {
  if (conversation.type !== CONVERSATION_TYPE.DIRECT) return {};

  const counterpartId = counterpartIdOf(conversation, viewerId);

  return counterpartId && isPendingRequest(conversation.id, counterpartId)
    ? { awaitingCounterpartAcceptance: true }
    : {};
}

/** Participações que cobrem o envio, menos o autor (decisão D7). */
function sendPeriodsOf(message) {
  return participants.filter(
    (period) =>
      period.conversationId === message.conversationId &&
      period.userId !== message.authorId &&
      period.joinedAt <= message.createdAt &&
      (!period.leftAt || period.leftAt > message.createdAt),
  );
}

function receiptOf(messageId, userId) {
  return receipts.get(receiptKey(messageId, userId)) ?? {};
}

/** `MessageDeliveryStatus` da mensagem (data-model.md, "Status resumido"). */
function deliveryStatusOf(message) {
  const counted = sendPeriodsOf(message).filter((period) => !period.leftAt);
  if (counted.length === 0) return MESSAGE_DELIVERY_STATUS.SENT;

  const items = counted.map((period) => receiptOf(message.id, period.userId));
  if (items.every((item) => item.readAt)) return MESSAGE_DELIVERY_STATUS.READ;
  if (items.every((item) => item.deliveredAt)) return MESSAGE_DELIVERY_STATUS.DELIVERED;

  return MESSAGE_DELIVERY_STATUS.SENT;
}

/**
 * `readCount` e `recipientsCount` (DEC-085 q1): só no grupo, com os
 * participantes do envio que continuam (DEC-053 q1). Quem chama já garante que
 * é o autor, como em `deliveryStatus` e em `receipt.updated`.
 */
function readCountsOf(message) {
  if (conversationById(message.conversationId)?.type !== CONVERSATION_TYPE.GROUP) return {};

  const counted = sendPeriodsOf(message).filter((period) => !period.leftAt);
  const readCount = counted.filter((period) => receiptOf(message.id, period.userId).readAt).length;

  return { readCount, recipientsCount: counted.length };
}

/** `Message.deliveryStatus`: só ao autor, fora do canal e da mensagem excluída. */
function deliveryStatusFor(message, viewerId) {
  if (message.authorId !== viewerId || message.deletion) return null;
  if (!hasReceipts(conversationById(message.conversationId))) return null;

  return deliveryStatusOf(message);
}

/** Mensagens de outro autor que `userId` vê no período vigente, sem as excluídas. */
function receivableMessages(conversation, userId, fromSeq, toSeq) {
  const period = currentPeriod(conversation.id, userId);
  if (!period || !hasReceipts(conversation)) return [];

  return visibleMessages(conversation, period).filter(
    (item) => item.authorId !== userId && !item.deletion && item.seq > fromSeq && item.seq <= toSeq,
  );
}

/**
 * Grava a entrega (e, com `read`, a leitura) das mensagens para `userId` e
 * manda `receipt.updated` ao autor de cada uma que mudou.
 */
function recordReceipts(conversation, userId, items, { read = false } = {}) {
  const at = nowIso();
  const changedByAuthor = new Map();

  for (const message of items) {
    const key = receiptKey(message.id, userId);
    const current = receipts.get(key) ?? {};
    const next = { ...current };
    if (!next.deliveredAt) next.deliveredAt = at;
    if (read && !next.readAt) next.readAt = at;
    if (next.deliveredAt === current.deliveredAt && next.readAt === current.readAt) continue;

    receipts.set(key, next);
    const changed = changedByAuthor.get(message.authorId) ?? [];
    changed.push(message);
    changedByAuthor.set(message.authorId, changed);
  }

  for (const [authorId, changed] of changedByAuthor) {
    publishMockReceiptUpdated(authorId, {
      conversationId: conversation.id,
      recipientId: userId,
      items: changed.map((message) => {
        const receipt = receiptOf(message.id, userId);

        return {
          messageId: message.id,
          seq: message.seq,
          deliveryStatus: deliveryStatusOf(message),
          ...readCountsOf(message),
          deliveredAt: receipt.deliveredAt,
          ...(receipt.readAt ? { readAt: receipt.readAt } : {}),
        };
      }),
    });
  }
}

/** Entrega implícita até `toSeq` (padrão: o `lastSeq` da conversa; decisão D2). */
function recordImplicitDelivery(conversation, userId, toSeq = conversation.lastSeq ?? 0) {
  recordReceipts(conversation, userId, receivableMessages(conversation, userId, 0, toSeq));
}

/** Leitura de (`fromSeq`, `toSeq`]; em Solicitações, só a entrega (decisão D4). */
function recordRead(conversation, userId, fromSeq, toSeq) {
  recordReceipts(conversation, userId, receivableMessages(conversation, userId, fromSeq, toSeq), {
    read: !isPendingRequest(conversation.id, userId),
  });
}

/** `confirmDelivery` de uma conexão: a inválida é ignorada (decisão D1). */
function confirmMockDelivery(userId, messageId) {
  const message = messages.find((item) => item.id === messageId);
  const conversation = message && conversationById(message.conversationId);
  if (!conversation) return;

  const items = receivableMessages(conversation, userId, message.seq - 1, message.seq);
  recordReceipts(conversation, userId, items);
}

/** As mensagens de exemplo já lidas por quem recebe começam entregues e lidas. */
function loadInitialReceipts() {
  for (const message of messages) {
    if (!hasReceipts(conversationById(message.conversationId))) continue;

    const at = new Date(Math.min(Date.parse(message.createdAt) + 60 * 1000, Date.now())).toISOString();
    for (const period of sendPeriodsOf(message)) {
      if ((period.lastReadSeq ?? 0) >= message.seq) {
        receipts.set(receiptKey(message.id, period.userId), { deliveredAt: at, readAt: at });
      }
    }
  }
}

/** Ordem de `recipients` (contrato, `getMessageInfo`). */
function compareRecipients(a, b) {
  if (a.readAt || b.readAt) {
    if (!a.readAt) return 1;
    if (!b.readAt) return -1;
    return b.readAt.localeCompare(a.readAt);
  }
  if (a.deliveredAt || b.deliveredAt) {
    if (!a.deliveredAt) return 1;
    if (!b.deliveredAt) return -1;
    return b.deliveredAt.localeCompare(a.deliveredAt);
  }

  return collator.compare(a.profile.name, b.profile.name);
}

/**
 * `getMessageInfo` (SPEC-025): quem recebeu e quem leu, só para o autor, na
 * conversa 1 pra 1 e no grupo. Recusas: 404 `CONVERSATION_NOT_FOUND`, 404
 * `MESSAGE_NOT_FOUND` (também na excluída, que não mostra mais o status), 409
 * `CONVERSATION_ACTION_NOT_ALLOWED` (outro autor ou canal) e 503 com a
 * variação `"error"`.
 */
export async function getMessageInfo(conversationId, messageId, context = {}) {
  if (messageInfoScenario === CHAT_MESSAGE_INFO_MOCK_SCENARIOS.SLOW) await mockTimeoutLatency();
  else await mockLatency();
  if (messageInfoScenario === CHAT_MESSAGE_INFO_MOCK_SCENARIOS.ERROR) {
    throw error(503, "SERVICE_UNAVAILABLE", "Serviço temporariamente indisponível. Tente novamente.");
  }

  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);
  const period = currentPeriod(conversation.id, viewerId);
  const message = findVisibleMessage(conversation, period, messageId);
  if (message.deletion) throw messageNotFound();
  if (message.authorId !== viewerId || !hasReceipts(conversation)) throw actionNotAllowed();

  const recipients = sendPeriodsOf(message)
    .map((item) => {
      const receipt = receiptOf(message.id, item.userId);
      const recipient = { profile: profileOf(item.userId) };
      if (receipt.deliveredAt) recipient.deliveredAt = receipt.deliveredAt;
      if (receipt.readAt) recipient.readAt = receipt.readAt;
      if (item.leftAt) recipient.leftAt = item.leftAt;

      return recipient;
    })
    .sort(compareRecipients);

  return {
    messageId: message.id,
    conversationId: conversation.id,
    seq: message.seq,
    deliveryStatus: deliveryStatusOf(message),
    recipients,
  };
}

/**
 * Deixa `userId` com a conversa 1 pra 1 em Solicitações (`pending`) ou aceita.
 * O aceite grava a leitura do que ele já tinha lido (decisão D4). Só para os
 * testes automatizados; a ligação real é da SPEC-023 (#160).
 */
export function setMockConversationRequestPending(conversationId, userId, pending) {
  const key = `${conversationId}|${userId}`;
  if (pending) {
    pendingRequests.add(key);
    return;
  }
  if (!pendingRequests.delete(key)) return;

  const conversation = conversationById(conversationId);
  const period = conversation && currentPeriod(conversationId, userId);
  if (period) recordRead(conversation, userId, 0, period.lastReadSeq ?? 0);
}

/**
 * Faz um colega receber as mensagens da conversa, como se abrisse o
 * aplicativo (entrega implícita). Só para os testes automatizados.
 */
export function simulateRecipientDelivery(conversationId, userId) {
  const conversation = conversationById(conversationId);
  if (conversation) recordImplicitDelivery(conversation, userId);
}

/**
 * Faz um colega ler a conversa até o fim, como `markConversationRead` do
 * aparelho dele. Só para os testes automatizados.
 */
export function simulateRecipientRead(conversationId, userId) {
  const conversation = conversationById(conversationId);
  const period = conversation && currentPeriod(conversationId, userId);
  if (!period) return;

  const previousReadSeq = period.lastReadSeq ?? 0;
  period.lastReadSeq = Math.max(previousReadSeq, conversation.lastSeq ?? 0);
  recordRead(conversation, userId, previousReadSeq, period.lastReadSeq);
}

resetChatMock();
