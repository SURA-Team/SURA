import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { mockLatency } from "../mocks/mock-latency";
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
  PARTICIPANT_ROLE,
  REALTIME_EVENT,
  VIEWER_LEFT_REASON,
} from "./chat-types";
import { messageWindowOf, readMessageWindowMode } from "./chat-message-window.mock";
import {
  buildMockRealtimeEvent,
  publishMockRealtimeEvent,
  registerMockRealtimeTicket,
  resetMockRealtime,
} from "./realtime/realtime-client.mock";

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
// SPEC-026 (T013): cada período guarda `joinedSeq` e `leftSeq` (o `lastSeq`
// da conversa na entrada e na saída) e `leftReason`; a pessoa vê as mensagens
// dos próprios períodos, por `seq` (pesquisa, R1). Quem participou e não
// participa mais lê a conversa, as mensagens e o histórico, só para leitura,
// e a conversa continua na lista (ADR-042, item 6; DEC-086 q1). As mensagens
// saem em janelas (`afterSeq`, `beforeSeq` e `aroundSeq`, pesquisa R2), em
// `chat-message-window.mock.js`. A pessoa fixa de teste desse histórico está
// nas fixtures (`MOCK_CHAT_HISTORY_FIXTURE`).
//
// `context` é `{ roles, userId }` de quem pergunta; na API, o servidor o obtém
// do token. As permissões vêm do papel, pelas fixtures de permissões.

let members;
let conversations;
let participants;
let history;
let messages;
let sequence;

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
  resetMockRealtime();
  loadInitialMessages();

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
    // Limites dos períodos de exemplo pela data, como na migração da SPEC-026
    // (pesquisa, R1).
    period.joinedSeq = seqBefore(period.conversationId, period.joinedAt);
    if (period.leftAt) {
      period.leftSeq = Math.max(period.joinedSeq, seqUntil(period.conversationId, period.leftAt));
    }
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

/** Maior `seq` da conversa com `createdAt` anterior a `iso`, ou 0. */
function seqBefore(conversationId, iso) {
  return messages
    .filter((item) => item.conversationId === conversationId && item.createdAt < iso)
    .reduce((max, item) => Math.max(max, item.seq), 0);
}

/** Maior `seq` da conversa com `createdAt` até `iso`, inclusive, ou 0. */
function seqUntil(conversationId, iso) {
  return messages
    .filter((item) => item.conversationId === conversationId && item.createdAt <= iso)
    .reduce((max, item) => Math.max(max, item.seq), 0);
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
function openPeriod(conversationId, userId, { role = PARTICIPANT_ROLE.MEMBER, canPublish = false, joinedAt = nowIso(), joinedSeq } = {}) {
  const lastSeq = conversationById(conversationId)?.lastSeq ?? 0;

  participants.push({
    conversationId,
    userId,
    role,
    canPublish,
    joinedAt,
    leftAt: null,
    lastReadSeq: lastSeq,
    // SPEC-026: a pessoa vê as mensagens com `seq` maior que este (pesquisa, R1).
    joinedSeq: joinedSeq ?? lastSeq,
  });
}

// `leftReason` como o `left_reason` do período (SPEC-022): `left`, `removed`,
// `transferred` ou `inactivated`.
function closePeriod(period, leftReason) {
  period.leftAt = nowIso();
  period.leftSeq = conversationById(period.conversationId)?.lastSeq ?? 0;
  period.leftReason = leftReason;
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
      closePeriod(period, member.status === "active" ? "transferred" : "inactivated");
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
    openPeriod(
      conversationId,
      member.id,
      reason ? {} : { joinedAt: channel.createdAt, joinedSeq: seqBefore(conversationId, channel.createdAt) },
    );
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

/** Todos os períodos de quem pergunta na conversa, do mais antigo ao mais recente. */
function periodsOf(conversationId, userId) {
  return participants.filter(
    (item) => item.conversationId === conversationId && item.userId === userId,
  );
}

/** O período vigente ou, sem ele, o último encerrado (SPEC-026). */
function latestPeriod(conversationId, userId) {
  const periods = periodsOf(conversationId, userId);

  return currentPeriod(conversationId, userId) ?? periods[periods.length - 1];
}

/**
 * A conversa das três leituras da SPEC-026 (`getConversation`,
 * `listConversationMessages` e `listConversationHistory`): de quem participa
 * ou participou (ADR-042, item 6). Quem nunca participou recebe 404.
 */
function findReadableConversation(conversationId, viewerId) {
  const id = String(conversationId ?? "").trim();
  const conversation = conversations.find((item) => item.id === id);

  if (!conversation || !latestPeriod(conversation.id, viewerId)) throw conversationNotFound();

  return conversation;
}

/**
 * Se a conversa aparece na lista de quem pergunta. A conversa 1 pra 1 aparece
 * ao colega só depois da primeira mensagem (`sendMessage`). Pela DEC-086 q1,
 * a conversa de que ele não participa mais continua na lista (SPEC-026).
 */
function isListed(conversation, viewerId) {
  if (!latestPeriod(conversation.id, viewerId)) return false;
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

const CONTRACT_LEFT_REASONS = new Set(Object.values(VIEWER_LEFT_REASON));

/**
 * `viewer` de quem não participa mais (SPEC-026, pesquisa R3): o papel do
 * último período, permissões falsas, `joinedAt`, `leftAt` e `leftReason`. O
 * `inactivated` da SPEC-022 não está no contrato e não sai.
 */
function formerViewerOf(period) {
  return {
    role: period.role,
    canPublish: false,
    canManageParticipants: false,
    canLeave: false,
    joinedAt: period.joinedAt,
    leftAt: period.leftAt,
    ...(CONTRACT_LEFT_REASONS.has(period.leftReason) ? { leftReason: period.leftReason } : {}),
  };
}

function viewerOf(conversation, period, readOnly, context) {
  if (period.leftAt) return formerViewerOf(period);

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
    // SPEC-026: entrada no período vigente (CHAT 26.07) e última leitura, para
    // abrir na primeira não lida (pesquisa, R6).
    joinedAt: period.joinedAt,
    lastReadSeq: period.lastReadSeq ?? 0,
  };
}

/** `ConversationSummary` como o servidor devolveria a quem pergunta. */
function presentSummary(conversation, context) {
  const viewerId = viewerIdOf(context);
  const period = latestPeriod(conversation.id, viewerId);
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

  const lastMessage = lastVisibleMessage(conversation, viewerId);
  // Quem não participa mais (SPEC-026, pesquisa R3): `lastSeq` é o da saída e
  // não há não lidas.
  const former = Boolean(period.leftAt);

  return {
    ...summary,
    readOnly,
    lastActivityAt: activityOf(conversation, viewerId),
    viewer: viewerOf(conversation, period, readOnly, context),
    ...(lastMessage ? { lastMessage: presentPreview(lastMessage) } : {}),
    lastSeq: former ? period.leftSeq ?? 0 : conversation.lastSeq ?? 0,
    hasUnread: !former && hasUnreadFor(conversation, period, viewerId),
  };
}

/**
 * As mensagens dos períodos de quem pergunta, por `seq` (SPEC-026, pesquisa
 * R1): `seq` maior que `joinedSeq` e até `leftSeq`, quando o período acabou.
 * Quem entra só vê dali em diante (DEC-017 q3), e quem saiu, até a saída.
 */
function visibleMessages(conversation, viewerId) {
  const periods = periodsOf(conversation.id, viewerId);

  return messages
    .filter(
      (item) =>
        item.conversationId === conversation.id &&
        periods.some(
          (period) =>
            item.seq > (period.joinedSeq ?? 0) &&
            (period.leftSeq === undefined || period.leftSeq === null || item.seq <= period.leftSeq),
        ),
    )
    .sort((a, b) => a.seq - b.seq);
}

function lastVisibleMessage(conversation, viewerId) {
  const visible = visibleMessages(conversation, viewerId);

  return visible[visible.length - 1];
}

function hasUnreadFor(conversation, period, viewerId) {
  const last = lastVisibleMessage(conversation, viewerId);

  return Boolean(last) && last.seq > (period.lastReadSeq ?? 0);
}

/**
 * `lastActivityAt` e a ordem da lista. Para quem não participa mais, a data da
 * última mensagem visível ou, sem ela, a da saída (D9 do plano da SPEC-026).
 */
function activityOf(conversation, viewerId) {
  const period = latestPeriod(conversation.id, viewerId);
  if (!period?.leftAt) return conversation.lastActivityAt;

  return lastVisibleMessage(conversation, viewerId)?.createdAt ?? period.leftAt;
}

/** `MessagePreview`: o começo do texto, até 200 pontos de código. */
function presentPreview(message) {
  return {
    id: message.id,
    seq: message.seq,
    authorId: message.authorId,
    authorName: profileOf(message.authorId).name,
    body: Array.from(message.body).slice(0, CHAT_MESSAGE_PREVIEW_MAX_LENGTH).join(""),
    createdAt: message.createdAt,
  };
}

/** `Message`. `clientMessageId` só para o autor. */
function presentMessage(message, viewerId) {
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

  return presented;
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

function presentHistoryItem(item, viewerId) {
  const result = { id: item.id, action: item.action, occurredAt: item.occurredAt };

  if (item.actorId) result.actor = profileOf(item.actorId);
  if (item.subjectId) result.subject = profileOf(item.subjectId);
  if (item.reason) result.reason = item.reason;
  // SPEC-026 (pesquisa, R5): o destino da transferência, só para o transferido.
  if (item.toPropertyId && item.subjectId === viewerId) {
    result.toProperty = chatPropertyOf(item.toPropertyId);
  }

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
    (conversation) => activityOf(conversation, viewerId),
    { cursor, limit: pageLimit },
  );

  return {
    items: page.items.map((conversation) => presentSummary(conversation, context)),
    nextCursor: page.nextCursor,
  };
}

/** `getConversation`. */
export async function getConversation(conversationId, context = {}) {
  await mockLatency();

  return presentConversation(findReadableConversation(conversationId, viewerIdOf(context)), context);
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

  closePeriod(period, "removed");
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

  closePeriod(period, "left");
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

/**
 * `listConversationHistory`: só o que ocorreu nos períodos de quem consulta
 * (DEC-017 q3), também para quem não participa mais (SPEC-026). O aviso
 * `propertyInactivated` aparece a quem participou do canal em qualquer período
 * (pesquisa, R4).
 */
export async function listConversationHistory(
  conversationId,
  { cursor, limit } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findReadableConversation(conversationId, viewerId);
  const periods = periodsOf(conversation.id, viewerId);
  const visible = history.filter(
    (item) =>
      item.conversationId === conversation.id &&
      (item.action === HISTORY_ACTION.PROPERTY_INACTIVATED ||
        periods.some(
          (period) =>
            item.occurredAt >= period.joinedAt && (!period.leftAt || item.occurredAt <= period.leftAt),
        )),
  );
  const page = paginateByCursor(visible, (item) => item.occurredAt, { cursor, limit });

  return {
    items: page.items.map((item) => presentHistoryItem(item, viewerId)),
    nextCursor: page.nextCursor,
  };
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

function writeMessage(conversation, authorId, body, clientMessageId) {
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
  conversation.lastActivityAt = createdAt;
  conversation.lastMessageAt = createdAt;

  // A própria mensagem enviada já conta como lida (contrato, `markConversationRead`).
  const period = currentPeriod(conversation.id, authorId);
  if (period) period.lastReadSeq = Math.max(period.lastReadSeq ?? 0, message.seq);

  publishMessageCreated(message);

  return message;
}

/**
 * `sendMessage`. Uma gravação por `clientMessageId` do autor: o mesmo valor com
 * o mesmo texto e conversa devolve a mensagem já gravada (HTTP 200 na API);
 * com texto ou conversa diferente, HTTP 409 `MESSAGE_CLIENT_ID_CONFLICT`.
 */
export async function sendMessage(conversationId, { clientMessageId, body } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const id = readClientMessageId(clientMessageId);
  const text = readBody(body);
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

  return presentMessage(writeMessage(conversation, viewerId, text, id), viewerId);
}

/**
 * `listConversationMessages`: as mensagens dos períodos de quem participa ou
 * participou (SPEC-026), em ordem crescente de `seq`, numa janela: sem modo,
 * as mais recentes; `afterSeq`, `beforeSeq` ou `aroundSeq`, um por chamada
 * (pesquisa, R2). Traz `hasMoreBefore` e `hasMoreAfter`, e `hasMore` como na
 * SPEC-024.
 */
export async function listConversationMessages(
  conversationId,
  { afterSeq, beforeSeq, aroundSeq, limit } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const pageLimit = readMessagesLimit(limit);
  const { mode, point, invalidField } = readMessageWindowMode({ afterSeq, beforeSeq, aroundSeq });
  if (invalidField) throw validationError(invalidField);

  const conversation = findReadableConversation(conversationId, viewerId);
  const page = messageWindowOf(visibleMessages(conversation, viewerId), {
    mode,
    point,
    limit: pageLimit,
  });

  return {
    items: page.items.map((item) => presentMessage(item, viewerId)),
    hasMore: page.hasMore,
    hasMoreBefore: page.hasMoreBefore,
    hasMoreAfter: page.hasMoreAfter,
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

  if (capped > (period.lastReadSeq ?? 0)) period.lastReadSeq = capped;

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

resetChatMock();
