import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { mockLatency, mockTimeoutLatency } from "../mocks/mock-latency";
import { getMockLatencyMs } from "../../config/env";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import {
  buildInitialChatConversations,
  buildInitialChatMembers,
  buildInitialChatMessages,
  buildInitialChatMutes,
  chatPropertyOf,
  MOCK_CHAT_CONVERSATION_IDS,
  namedPropertyOf,
  propertyChannelIdOf,
  propertyTypeOf,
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
  CHAT_REQUEST_EXCERPT_MAX_LENGTH,
  CONVERSATION_TYPE,
  HISTORY_ACTION,
  MESSAGE_DELIVERY_STATUS,
  MUTE_DURATION,
  PARTICIPANT_ROLE,
  PROPERTY_TYPE,
  PUBLISH_RESTRICTION,
  REALTIME_EVENT,
  VIEWER_LEFT_REASON,
  REQUEST_FOLDER,
  REQUEST_STATUS,
  CHAT_ALBUM_MAX_IMAGES,
  CHAT_AUDIO_MAX_SECONDS,
  FILE_IN_QUARANTINE,
  MESSAGE_ATTACHMENT_STATUS,
  MESSAGE_ATTACHMENT_TYPE,
} from "./chat-types";
import { messageWindowOf, readMessageWindowMode } from "./chat-message-window.mock";
import {
  buildMockRealtimeEvent,
  publishMockReceiptUpdated,
  publishMockRealtimeEvent,
  registerMockRealtimeTicket,
  refreshMockPresence,
  resetMockRealtime,
  setMockDeliveryConfirmationHandler,
  setMockPresenceMemberResolver,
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
  MESSAGE_REFERENCE_STATE,
  TASK_CREATED_KIND,
} from "./message-change-types";
import {
  mockCanPinMessages,
  presentMockPinnedMessages,
  syncMockSavedMessage,
  withMockViewerMarks,
} from "./saved-messages-service.mock";
import { withMockReactions } from "./reactions-service.mock";
import { stickerOf } from "@/features/chat/sticker-model";
import { mockChatAttachmentFile } from "../files/files-service.mock";
import { FILE_STATUS } from "../files/file-types";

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
// SPEC-026 (T013): cada período guarda `joinedSeq` e `leftSeq` (o `lastSeq`
// da conversa na entrada e na saída) e `leftReason`; a pessoa vê as mensagens
// dos próprios períodos, por `seq` (pesquisa, R1). Quem participou e não
// participa mais lê a conversa, as mensagens e o histórico, só para leitura,
// e a conversa continua na lista (ADR-042, item 6; DEC-086 q1). As mensagens
// saem em janelas (`afterSeq`, `beforeSeq` e `aroundSeq`, pesquisa R2), em
// `chat-message-window.mock.js`. A pessoa fixa de teste desse histórico está
// nas fixtures (`MOCK_CHAT_HISTORY_FIXTURE`).
// SPEC-023: Solicitações e perfil restrito. Cada período da conversa 1 pra 1
// guarda `requestStatus`, `requestFirstSeq` e `continuationAuthorizedAt`, com as
// transições do modelo de dados da spec; `listConversations` deixa de trazer as
// solicitações; as recusas 403 do perfil restrito; e as seis operações novas.
// As permissões do colega vêm de `chatPermissions` do membro, como o
// `chatPermissions` do diretório de Usuários.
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
// SPEC-028: período de participação → `{ duration, until? }`. O silêncio acaba
// com o período: quem sai e volta começa sem silêncio (plano, D1).
let mutes;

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
  mutes = new WeakMap();
  resetMockRealtime();
  setMockDeliveryConfirmationHandler(confirmMockDelivery);
  // SPEC-027: a presença confere a situação e o perfil restrito do colega.
  setMockPresenceMemberResolver(presenceMemberOf);
  resetLinkPreviewMock();
  loadInitialMessages();
  loadInitialReceipts();

  for (const member of members.values()) syncAutomaticChannels(member, null);
  loadInitialMutes();
}

/** Silêncios de exemplo (SPEC-028, T002), sempre sem prazo. */
function loadInitialMutes() {
  for (const { conversationId, userId, duration } of buildInitialChatMutes()) {
    const period = currentPeriod(conversationId, userId);
    if (period) mutes.set(period, { duration });
  }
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

/** `search` com menos de 2 ou mais de 100 caracteres. Um emoji conta como 1. */
function hasInvalidSearchLength(term) {
  const { length } = Array.from(term);

  return length > 0 && (length < 2 || length > 100);
}

function forbidden(permission) {
  return error(403, "FORBIDDEN", "Você não tem permissão para esta ação.", {
    requiredPermission: permission,
  });
}

function conversationNotFound() {
  return error(404, CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND, "Conversa não encontrada.");
}

/** SPEC-030 (T062): figurinha não tem texto a editar. */
function kindNotEditable() {
  return error(409, "KIND_NOT_EDITABLE", "Esta mensagem não pode ser editada.");
}

/**
 * SPEC-030 (T061): `kind` e `stickerId` do envio, como no servidor. Devolve o
 * id da figurinha, ou `null` no texto. Figurinha fora da lista, figurinha com
 * texto e `stickerId` fora de `kind: sticker` são HTTP 400.
 */
function readSticker(kind, stickerId, body) {
  if (kind === undefined || kind === MESSAGE_KIND.TEXT) {
    if (stickerId !== undefined) throw validationError("stickerId");
    return null;
  }
  if (kind !== MESSAGE_KIND.STICKER) throw validationError("kind");
  if (!stickerOf(stickerId)) throw validationError("stickerId");
  if (body !== undefined) throw validationError("body");

  return stickerId;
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

// --- Perfil restrito (SPEC-023, pesquisa R7 e R8) --------------------------------

/** As duas permissões do perfil restrito de quem pergunta, pelo papel. */
function viewerFlagsOf(context) {
  return {
    restricted: hasPermission(context, PERMISSIONS.CHAT_RESTRICTED_PROFILE_APPLY),
    canContact: hasPermission(context, PERMISSIONS.CHAT_RESTRICTED_PROFILES_CONTACT),
  };
}

/** As do colega, por `chatPermissions` do membro. */
function memberFlagsOf(userId) {
  const codes = members.get(userId)?.chatPermissions ?? [];

  return {
    restricted: codes.includes(PERMISSIONS.CHAT_RESTRICTED_PROFILE_APPLY),
    canContact: codes.includes(PERMISSIONS.CHAT_RESTRICTED_PROFILES_CONTACT),
  };
}

/** Quem age não pode iniciar conversa com o colega nem pô-lo num grupo ou canal manual. */
function blocksNewContact(actorFlags, colleagueId) {
  return memberFlagsOf(colleagueId).restricted && !actorFlags.canContact;
}

/** Situação do colega para a presença (SPEC-027): `{ active, restricted }` ou `null`. */
function presenceMemberOf(userId) {
  if (!members.has(userId)) return null;

  return { active: isActiveMember(userId), restricted: memberFlagsOf(userId).restricted };
}

function restrictedForbidden() {
  return forbidden(PERMISSIONS.CHAT_RESTRICTED_PROFILES_CONTACT);
}

/** A conversa 1 pra 1 está fechada para quem pergunta pelo perfil restrito do colega. */
function isRestrictedForViewer(conversation, viewerId, context) {
  if (conversation.type !== CONVERSATION_TYPE.DIRECT) return false;

  const counterpartId = counterpartIdOf(conversation, viewerId);
  if (!counterpartId) return false;

  const counterpartPeriod = currentPeriod(conversation.id, counterpartId);

  return (
    blocksNewContact(viewerFlagsOf(context), counterpartId) &&
    !counterpartPeriod?.continuationAuthorizedAt
  );
}

/** Grava a autorização de continuação, se quem age tem perfil restrito (R8). */
function recordContinuation(period, flags) {
  if (flags.restricted && !period.continuationAuthorizedAt) {
    period.continuationAuthorizedAt = nowIso();
  }
}

function setRequestStatus(period, status, firstSeq = period.requestFirstSeq) {
  period.requestStatus = status;
  period.requestFirstSeq = firstSeq;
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
function openPeriod(
  conversationId,
  userId,
  {
    role = PARTICIPANT_ROLE.MEMBER,
    canPublish = false,
    joinedAt = nowIso(),
    joinedSeq,
    requestStatus = null,
  } = {},
) {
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
    // Só na conversa 1 pra 1 (SPEC-023).
    requestStatus,
    requestFirstSeq: null,
    continuationAuthorizedAt: null,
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
  // SPEC-027: inativação e reativação mudam a presença de quem assina.
  if (reason) refreshMockPresence();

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
  // SPEC-026: a conversa de que a pessoa não participa mais continua na lista.
  const period = latestPeriod(conversation.id, viewerId);
  if (!period) return false;
  if (conversation.type !== CONVERSATION_TYPE.DIRECT) return true;
  // A solicitação fica fora da lista principal (SPEC-023, R10).
  if (period.requestStatus && period.requestStatus !== "accepted") return false;

  return conversation.createdBy === viewerId || Boolean(conversation.lastMessageAt);
}

// --- Apresentação ----------------------------------------------------------

/** `ChatProfile`: nome, cargo e propriedade, nunca telefone nem e-mail (DEC-003 q3). */
/** `ChatProfile` do colega, para o mock das reações (SPEC-030), que não lê o estado deste mock. */
export function mockChatProfileOf(userId) {
  return profileOf(userId);
}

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
 * último período, permissões falsas, `joinedAt`, `leftAt` e `leftReason`. Motivo
 * fora do contrato não sai.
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

  const viewer = {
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
    canModerateMessages: canModerateMessagesIn(conversation, period, context),
    canPinMessages: mockCanPinMessages(conversation, period, readOnly, context),
    ...awaitingAcceptanceOf(conversation, period.userId),
  };

  if (conversation.type !== CONVERSATION_TYPE.DIRECT) return viewer;

  // SPEC-023: perfil restrito e estado da solicitação.
  const viewerId = period.userId;
  const counterpartId = counterpartIdOf(conversation, viewerId);
  if (isRestrictedForViewer(conversation, viewerId, context)) {
    viewer.canPublish = false;
    viewer.publishRestriction = PUBLISH_RESTRICTION.RESTRICTED_COUNTERPART;
  }
  if (
    viewerFlagsOf(context).restricted &&
    counterpartId &&
    !memberFlagsOf(counterpartId).canContact &&
    !period.continuationAuthorizedAt
  ) {
    viewer.canAuthorizeContinuation = true;
  }
  if (period.requestStatus && period.requestStatus !== "accepted") {
    viewer.requestStatus = period.requestStatus;
  }

  return viewer;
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
    ...(lastMessage ? { lastMessage: presentPreview(lastMessage, viewerId) } : {}),
    lastSeq: former ? period.leftSeq ?? 0 : conversation.lastSeq ?? 0,
    hasUnread: !former && hasUnreadFor(conversation, period, viewerId),
    // SPEC-028: contador e silêncio vigente (`notification-state` no fim do arquivo).
    unreadCount: former ? 0 : unreadCountFor(conversation, period, viewerId),
    ...(former ? {} : presentMuteOf(period)),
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

/**
 * SPEC-030 (N6 e N7): a resposta em thread fica fora da lista principal, da
 * prévia e do `hasUnread`; sai só em `listThreadMessages`.
 */
function mainMessages(conversation, viewerId) {
  return visibleMessages(conversation, viewerId).filter((item) => !item.threadRootId);
}

function lastVisibleMessage(conversation, viewerId) {
  const visible = mainMessages(conversation, viewerId);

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

/**
 * `MessagePreview`: o começo do texto sem a marcação, até 200 pontos de
 * código. Como no servidor, a limpeza vem antes do corte (SPEC-032, cenário 1.7).
 */
function presentPreview(message, viewerId) {
  // SPEC-029: quantos anexos quem consulta recebe (`attachmentCount`).
  const attachmentCount =
    message.attachments && !message.deletion ? presentAttachments(message, viewerId).length : 0;
  return {
    id: message.id,
    seq: message.seq,
    authorId: message.authorId,
    authorName: profileOf(message.authorId).name,
    kind: message.kind ?? MESSAGE_KIND.TEXT,
    ...(message.deletion
      ? { deletion: message.deletion }
      : {
          body: Array.from(plainText(message.body ?? "")).slice(0, CHAT_MESSAGE_PREVIEW_MAX_LENGTH).join(""),
        }),
    ...(attachmentCount > 0 ? { attachmentCount } : {}),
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
    createdAt: message.createdAt,
  };
  // `body` só existe com texto: a figurinha e o aviso de tarefa vêm sem ele (contrato).
  if (message.body !== null && message.body !== undefined) presented.body = message.body;

  if (message.clientMessageId && message.authorId === viewerId) {
    presented.clientMessageId = message.clientMessageId;
  }

  // SPEC-032: a prévia ligada no envio (`Message.linkPreview`).
  const linkPreview = linkPreviewOfMessage(message.linkPreviewId);
  if (linkPreview) presented.linkPreview = linkPreview;
  // SPEC-030: as menções como foram gravadas.
  if (message.mentions?.length) presented.mentions = message.mentions.map((item) => ({ ...item }));
  // SPEC-030 (R4 e R5): a citação como quem lê a vê, a thread da resposta e o
  // resumo da thread na raiz.
  if (message.replyToMessageId) presented.replyTo = presentReplyTo(message.replyToMessageId, viewerId);
  if (message.threadRootId) presented.threadRootId = message.threadRootId;
  if (message.stickerId) presented.sticker = { id: message.stickerId };
  if (message.task) presented.task = { ...message.task };
  // SPEC-029: `kind` e os anexos que quem lê pode ver.
  if (message.attachments) {
    presented.kind = message.kind;
    presented.attachments = presentAttachments(message, viewerId);
  }
  const thread = threadSummaryOf(message, viewerId);
  if (thread) presented.thread = thread;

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
  detail.pinnedMessages = presentMockPinnedMessages(
    conversation.id,
    currentPeriod(conversation.id, viewerIdOf(context)),
  );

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

  const conversation = findReadableConversation(conversationId, viewerIdOf(context));
  // SPEC-025 (decisão D2): abrir a conversa conta como entrega até o `lastSeq`.
  // Quem não participa mais (SPEC-026) não tem período vigente e nada entrega.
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
  // Colega com perfil restrito, sem a permissão de contato: nada é criado.
  if (blocksNewContact(viewerFlagsOf(context), userId)) throw restrictedForbidden();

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
  // Quem abre fica com a conversa aceita; o colega a recebe em Solicitações.
  openPeriod(conversation.id, viewerId, { joinedAt: createdAt, requestStatus: "accepted" });
  openPeriod(conversation.id, userId, {
    joinedAt: createdAt,
    requestStatus: REQUEST_STATUS.PENDING,
  });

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

  const isChannel = kind === CHANNEL_KIND.MANUAL;
  // Grupo ou canal manual com pessoa de perfil restrito, sem a permissão de
  // contato (SPEC-023, R9; ADR-064).
  if (others.some((id) => blocksNewContact(viewerFlagsOf(context), id))) {
    throw restrictedForbidden();
  }

  const createdAt = nowIso();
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
  // Só quem entra agora: quem já participa é ignorado, mesmo restrito (ADR-064, item 4).
  const newIds = ids.filter((id) => !currentPeriod(conversation.id, id));
  if (newIds.some((id) => blocksNewContact(viewerFlagsOf(context), id))) {
    throw restrictedForbidden();
  }

  for (const id of newIds) {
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
  // A conversa só leitura prevalece sobre o perfil restrito (SPEC-023, R7).
  if (readOnly) throw actionNotAllowed();
  if (isRestrictedForViewer(conversation, viewerId, context)) throw restrictedForbidden();
  if (!viewerOf(conversation, period, readOnly, context).canPublish) throw actionNotAllowed();
}

/**
 * Transições do envio na conversa 1 pra 1 (SPEC-023, modelo de dados): quem
 * envia aceita, e quem tem perfil restrito autoriza a continuação; quem recebe
 * tem a solicitação aberta ou reaberta.
 */
function applyRequestTransitions(conversation, authorId, seq, authorFlags) {
  if (conversation.type !== CONVERSATION_TYPE.DIRECT) return;

  const authorPeriod = currentPeriod(conversation.id, authorId);
  if (authorPeriod) {
    if (authorPeriod.requestStatus !== "accepted") setRequestStatus(authorPeriod, "accepted");
    recordContinuation(authorPeriod, authorFlags);
  }

  const counterpartId = counterpartIdOf(conversation, authorId);
  const recipient = counterpartId ? currentPeriod(conversation.id, counterpartId) : null;
  if (!recipient) return;

  if (
    recipient.requestStatus === REQUEST_STATUS.DELETED ||
    (recipient.requestStatus === REQUEST_STATUS.PENDING && !recipient.requestFirstSeq)
  ) {
    setRequestStatus(recipient, REQUEST_STATUS.PENDING, seq);
  }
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

// SPEC-030 (R3): a mesma regra de `validate_mentions` do servidor.
const MENTIONS_MAX_ITEMS = 50;

/**
 * `mentions` de `sendMessage` e `editMessage`, conferidas como no servidor: o
 * trecho começa com `@`, cabe no texto e não se sobrepõe a outro; `user` só de
 * quem participa hoje, sem ser o autor (400 `mention_not_participant`);
 * `everyone` só em grupo e canal (403 `MENTION_NOT_ALLOWED`). Quem chega aqui
 * já passou pela regra de quem escreve. Devolve a lista na ordem do texto, ou
 * `null` sem menção.
 */
function readMentions(mentions, body, conversation, authorId) {
  if (mentions === undefined) return null;
  if (!Array.isArray(mentions) || mentions.length > MENTIONS_MAX_ITEMS) throw validationError("mentions");
  if (mentions.length === 0) return null;

  const codePoints = Array.from(body);
  const sorted = [...mentions].sort((a, b) => (a?.offset ?? 0) - (b?.offset ?? 0));
  let end = 0;
  for (const item of sorted) {
    const valid =
      item &&
      ["user", "everyone"].includes(item.type) &&
      Number.isInteger(item.offset) &&
      Number.isInteger(item.length) &&
      item.offset >= end &&
      item.length >= 2 &&
      item.offset + item.length <= codePoints.length &&
      codePoints[item.offset] === "@" &&
      (item.type === "user" ? typeof item.userId === "string" && item.userId : item.userId === undefined);
    if (!valid) throw validationError("mentions");
    end = item.offset + item.length;
  }

  const participantIds = new Set(currentPeriods(conversation.id).map((period) => period.userId));
  for (const item of sorted) {
    if (item.type === "everyone" && conversation.type === CONVERSATION_TYPE.DIRECT) {
      throw error(403, "MENTION_NOT_ALLOWED", "Você não pode mencionar todos nesta conversa.", {
        reason: "everyone_not_allowed",
      });
    }
    if (item.type === "user" && (item.userId === authorId || !participantIds.has(item.userId))) {
      throw error(400, "VALIDATION_ERROR", "Um ou mais campos são inválidos.", {
        field: "mentions",
        reason: "mention_not_participant",
      });
    }
  }

  return sorted.map((item) => ({
    type: item.type,
    ...(item.type === "user" ? { userId: item.userId } : {}),
    offset: item.offset,
    length: item.length,
  }));
}

// --- SPEC-030, história 3: citação e thread ------------------------------------

const REPLY_EXCERPT_MAX_LENGTH = 120;

function isInPeriodsOf(message, viewerId) {
  return periodsOf(message.conversationId, viewerId).some(
    (period) =>
      message.seq > (period.joinedSeq ?? 0) &&
      (period.leftSeq === undefined || period.leftSeq === null || message.seq <= period.leftSeq),
  );
}

/**
 * `MessageReplyTo`, lida na hora (pesquisa R4): expurgada ou de antes da
 * entrada de quem lê, só `unavailable`; excluída, só o aviso; senão, autor,
 * tipo e o começo do texto sem marcação, até 120 pontos de código.
 */
function presentReplyTo(messageId, viewerId) {
  const quoted = messages.find((item) => item.id === messageId);
  if (!quoted || !isInPeriodsOf(quoted, viewerId)) return { messageId, unavailable: true };
  if (quoted.deletion) return { messageId, seq: quoted.seq, deletion: { ...quoted.deletion } };

  const kind = quoted.kind ?? MESSAGE_KIND.TEXT;
  return {
    messageId,
    seq: quoted.seq,
    author: profileOf(quoted.authorId),
    kind,
    ...(kind === MESSAGE_KIND.TEXT
      ? {
          excerpt: Array.from(plainText(quoted.body).split(/\s+/).filter(Boolean).join(" "))
            .slice(0, REPLY_EXCERPT_MAX_LENGTH)
            .join(""),
        }
      : {}),
  };
}

function visibleThreadReplies(root, viewerId) {
  return messages
    .filter((item) => item.threadRootId === root.id && isInPeriodsOf(item, viewerId))
    .sort((a, b) => a.seq - b.seq);
}

/** `MessageThread`: respostas não excluídas visíveis a quem lê (pesquisa R5). */
function threadSummaryOf(message, viewerId) {
  if (message.threadRootId) return null;
  const replies = visibleThreadReplies(message, viewerId).filter((item) => !item.deletion);
  if (replies.length === 0) return null;

  return { replyCount: replies.length, lastReplyAt: replies[replies.length - 1].createdAt };
}

/**
 * A citada ou a raiz do envio, como no servidor: citar e responder em thread
 * são excludentes (400 em `threadRootId`); o alvo existe, é desta conversa,
 * visível ao autor e não excluído, e a raiz não é resposta em thread (404).
 */
function readReplyTarget(conversation, viewerId, replyToMessageId, threadRootId) {
  if (replyToMessageId === null) throw validationError("replyToMessageId");
  if (threadRootId === null) throw validationError("threadRootId");
  if (replyToMessageId !== undefined && threadRootId !== undefined) throw validationError("threadRootId");
  const targetId = replyToMessageId ?? threadRootId;
  if (targetId === undefined) return;

  const target = messages.find((item) => item.id === targetId);
  if (
    !target ||
    target.conversationId !== conversation.id ||
    target.deletion ||
    !isInPeriodsOf(target, viewerId) ||
    (threadRootId !== undefined && target.threadRootId)
  ) {
    throw messageNotFound();
  }
}

/**
 * `listThreadMessages`: a raiz e as respostas visíveis, da mais antiga para a
 * mais recente, por cursor. A raiz excluída abre a thread com o aviso.
 */
export async function listThreadMessages(conversationId, messageId, { cursor, limit } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);
  const size = limit === undefined ? THREAD_PAGE_LIMIT : Number(limit);
  if (!Number.isInteger(size) || size < 1 || size > THREAD_MAX_PAGE_LIMIT) throw validationError("limit");
  const offset = cursor ? Number.parseInt(String(cursor), 10) : 0;
  if (!Number.isInteger(offset) || offset < 0) throw validationError("cursor");

  const root = messages.find(
    (item) =>
      item.id === messageId &&
      item.conversationId === conversation.id &&
      !item.threadRootId &&
      isInPeriodsOf(item, viewerId),
  );
  if (!root) throw messageNotFound();

  const replies = visibleThreadReplies(root, viewerId);
  const page = replies.slice(offset, offset + size);
  const present = (item) =>
    withMockReactions(withMockViewerMarks(presentMessage(item, viewerId), viewerId), viewerId);

  return {
    root: present(root),
    items: page.map(present),
    nextCursor: offset + size < replies.length ? String(offset + size) : null,
  };
}

const THREAD_PAGE_LIMIT = 30;
const THREAD_MAX_PAGE_LIMIT = 100;

function writeMessage(
  conversation,
  authorId,
  body,
  clientMessageId,
  authorFlags,
  linkPreviewId = null,
  mentions = null,
  { replyToMessageId, threadRootId, stickerId, task, attachmentKind, attachments } = {},
) {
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
    ...(mentions ? { mentions } : {}),
    ...(replyToMessageId ? { replyToMessageId } : {}),
    ...(threadRootId ? { threadRootId } : {}),
    // SPEC-030 (T061): a figurinha, sem texto.
    ...(stickerId ? { kind: MESSAGE_KIND.STICKER, stickerId } : {}),
    // SPEC-030 (T076): o aviso de tarefa criada, com o título daquele momento.
    ...(task ? { kind: TASK_CREATED_KIND, task: { ...task } } : {}),
    // SPEC-029: os anexos, com o `fileId` só no mock (nunca devolvido).
    ...(attachments ? { kind: attachmentKind, attachments } : {}),
  };
  messages.push(message);
  // SPEC-032: a prévia que não confere é ignorada, e a mensagem sai sem ela.
  message.linkPreviewId =
    body === null ? null : attachMockLinkPreview(linkPreviewId, { messageId: message.id, authorId, body });
  conversation.lastActivityAt = createdAt;
  conversation.lastMessageAt = createdAt;

  // A própria mensagem enviada já conta como lida (contrato, `markConversationRead`).
  const period = currentPeriod(conversation.id, authorId);
  const previousReadSeq = period?.lastReadSeq ?? 0;
  if (period) period.lastReadSeq = Math.max(period.lastReadSeq ?? 0, message.seq);

  applyRequestTransitions(
    conversation,
    authorId,
    message.seq,
    authorFlags ?? memberFlagsOf(authorId),
  );

  publishMessageCreated(message);
  if (attachments) watchAttachmentVerification(message);
  // SPEC-030 (R5): a raiz vai de novo, com `thread.replyCount` novo.
  if (threadRootId) {
    const root = messages.find((item) => item.id === threadRootId);
    if (root) publishMessageUpdated(root);
  }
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
  { clientMessageId, body, linkPreviewId, mentions, replyToMessageId, threadRootId, kind, stickerId, attachments } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const id = readClientMessageId(clientMessageId);
  // SPEC-029: a mensagem com anexo.
  if (ATTACHMENT_KINDS.has(kind) || attachments !== undefined) {
    return sendAttachmentMessage(
      conversationId,
      { id, body, kind, attachments, linkPreviewId, mentions, replyToMessageId, threadRootId, stickerId },
      context,
    );
  }
  const sticker = readSticker(kind, stickerId, body);
  if (sticker && mentions?.length) throw validationError("mentions");
  const text = sticker ? null : readBody(body);
  const previewId = readLinkPreviewId(linkPreviewId);
  const conversation = findVisibleConversation(conversationId, viewerId);

  const existing = messages.find(
    (item) => item.authorId === viewerId && item.clientMessageId === id,
  );
  if (existing) {
    const sameSticker = (existing.stickerId ?? null) === sticker;
    if (existing.conversationId !== conversation.id || existing.body !== text || !sameSticker) {
      throw messageClientIdConflict();
    }

    return presentMessage(existing, viewerId);
  }

  const period = currentPeriod(conversation.id, viewerId);
  requireCanSend(conversation, period, viewerId, context);
  const checkedMentions = readMentions(mentions, text, conversation, viewerId);
  readReplyTarget(conversation, viewerId, replyToMessageId, threadRootId);

  return presentMessage(
    writeMessage(conversation, viewerId, text, id, viewerFlagsOf(context), previewId, checkedMentions, {
      replyToMessageId,
      threadRootId,
      stickerId: sticker,
    }),
    viewerId,
  );
}

// --- SPEC-029: anexos ------------------------------------------------------------

const ATTACHMENT_KINDS = new Set(Object.values(MESSAGE_ATTACHMENT_TYPE));
const IMAGE_CONTENT_TYPES = new Set(["image/jpeg", "image/png", "image/heic", "image/webp"]);
const DOCUMENT_CONTENT_TYPES = new Set([
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  "text/plain",
  "text/csv",
]);
const AUDIO_CONTENT_TYPES = new Set(["audio/mp4"]);
const CONTENT_TYPES_BY_KIND = Object.freeze({
  [MESSAGE_ATTACHMENT_TYPE.IMAGE]: IMAGE_CONTENT_TYPES,
  [MESSAGE_ATTACHMENT_TYPE.DOCUMENT]: DOCUMENT_CONTENT_TYPES,
  [MESSAGE_ATTACHMENT_TYPE.AUDIO]: AUDIO_CONTENT_TYPES,
});
// A rotina de verificação do Chat (pesquisa, R4) passa a cada 5 s no servidor;
// no mock, a cada 4 vezes a latência, até 30 vezes.
const VERIFY_INTERVAL_FACTOR = 4;
const VERIFY_MAX_ROUNDS = 30;

/** Situação do anexo pelo estado do arquivo no Serviço de Arquivos (pesquisa, R4). */
function attachmentStatusOf(fileStatus) {
  if (fileStatus === FILE_STATUS.RELEASED) return MESSAGE_ATTACHMENT_STATUS.AVAILABLE;
  if (fileStatus === FILE_STATUS.REMOVED || !fileStatus) return MESSAGE_ATTACHMENT_STATUS.REJECTED;
  return MESSAGE_ATTACHMENT_STATUS.VERIFYING;
}

/**
 * Confere os anexos do envio como o Chat confere pelo resumo do arquivo
 * (pesquisa, R3): quantidade por `kind`, tipo do conteúdo, finalidade, autor,
 * legenda só em imagem e duração só (e sempre) em áudio. Qualquer falha é o
 * mesmo HTTP 400 em `attachments`, sem dizer qual caso.
 */
function readAttachments(kind, attachments, body, viewerId) {
  if (!ATTACHMENT_KINDS.has(kind)) throw validationError("kind");
  if (!Array.isArray(attachments) || attachments.length < 1) throw validationError("attachments");
  const max = kind === MESSAGE_ATTACHMENT_TYPE.IMAGE ? CHAT_ALBUM_MAX_IMAGES : 1;
  if (attachments.length > max) throw validationError("attachments");
  if (body !== undefined && kind !== MESSAGE_ATTACHMENT_TYPE.IMAGE) throw validationError("body");
  const fileIds = new Set();

  return attachments.map((item, position) => {
    const file = mockChatAttachmentFile(item?.fileId);
    const accepted =
      file &&
      !fileIds.has(file.id) &&
      file.purpose === "chatAttachment" &&
      file.uploadedById === viewerId &&
      file.status !== FILE_STATUS.REMOVED &&
      CONTENT_TYPES_BY_KIND[kind].has(file.contentType);
    if (!accepted) throw validationError("attachments");
    fileIds.add(file.id);
    const isAudio = kind === MESSAGE_ATTACHMENT_TYPE.AUDIO;
    const duration = item.durationSeconds;
    if (isAudio && !(Number.isInteger(duration) && duration >= 1 && duration <= CHAT_AUDIO_MAX_SECONDS)) {
      throw validationError("attachments");
    }
    if (!isAudio && duration !== undefined) throw validationError("attachments");

    return {
      id: nextId("att"),
      fileId: file.id,
      type: kind,
      contentType: file.contentType,
      sizeBytes: file.sizeBytes,
      position,
      ...(kind === MESSAGE_ATTACHMENT_TYPE.DOCUMENT ? { name: file.name } : {}),
      ...(isAudio ? { durationSeconds: duration } : {}),
    };
  });
}

/** O anexo como quem lê o vê: sem `fileId`; o reprovado só para o autor. */
function presentAttachments(message, viewerId) {
  return message.attachments
    .map((attachment) => {
      const status = attachmentStatusOf(mockChatAttachmentFile(attachment.fileId)?.status);
      const { fileId: _fileId, position: _position, ...visible } = attachment;
      return { ...visible, status };
    })
    .filter((attachment) => attachment.status !== MESSAGE_ATTACHMENT_STATUS.REJECTED || message.authorId === viewerId);
}

/** Assinatura das situações dos anexos, para saber quando mudaram. */
function attachmentStatesOf(message) {
  return message.attachments.map((item) => attachmentStatusOf(mockChatAttachmentFile(item.fileId)?.status)).join(",");
}

/**
 * A rotina de verificação do Chat (pesquisa, R4): quando a situação de algum
 * anexo muda, a mensagem vai de novo por `message.updated`.
 */
function watchAttachmentVerification(message) {
  let rounds = 0;
  let last = attachmentStatesOf(message);
  if (!last.includes(MESSAGE_ATTACHMENT_STATUS.VERIFYING)) return;

  const check = () => {
    rounds += 1;
    if (!messages.includes(message) || message.deletion) return;
    const current = attachmentStatesOf(message);
    if (current !== last) {
      last = current;
      publishMessageUpdated(message);
    }
    if (current.includes(MESSAGE_ATTACHMENT_STATUS.VERIFYING) && rounds < VERIFY_MAX_ROUNDS) schedule();
  };
  const schedule = () => setTimeout(check, Math.max(50, getMockLatencyMs() * VERIFY_INTERVAL_FACTOR));
  schedule();
}

/** `sendMessage` com anexo (SPEC-029): imagem (1 a 10, legenda opcional), documento ou áudio. */
async function sendAttachmentMessage(conversationId, input, context) {
  const viewerId = viewerIdOf(context);
  const { id, body, kind, attachments } = input;
  if (input.stickerId !== undefined || input.mentions?.length || input.linkPreviewId) {
    throw validationError("attachments");
  }
  if (!ATTACHMENT_KINDS.has(kind)) throw validationError("kind");
  const caption = body === undefined ? null : readBody(body);
  const conversation = findVisibleConversation(conversationId, viewerId);

  const existing = messages.find((item) => item.authorId === viewerId && item.clientMessageId === id);
  if (existing) {
    if (existing.conversationId !== conversation.id || (existing.body ?? null) !== caption || existing.kind !== kind) {
      throw messageClientIdConflict();
    }
    return presentMessage(existing, viewerId);
  }

  // Quem pode escrever vem antes de qualquer conferência do arquivo (FR-007).
  const period = currentPeriod(conversation.id, viewerId);
  requireCanSend(conversation, period, viewerId, context);
  const checked = readAttachments(kind, attachments, body, viewerId);
  readReplyTarget(conversation, viewerId, input.replyToMessageId, input.threadRootId);

  return presentMessage(
    writeMessage(conversation, viewerId, caption, id, viewerFlagsOf(context), null, null, {
      replyToMessageId: input.replyToMessageId,
      threadRootId: input.threadRootId,
      attachmentKind: kind,
      attachments: checked,
    }),
    viewerId,
  );
}

/**
 * `getMessageAttachmentUrl` (SPEC-029): a URL de 15 minutos a quem lê a
 * mensagem. Fora dos períodos, excluída, anexo de outra mensagem ou reprovado
 * para quem não é o autor: 404 `MESSAGE_NOT_FOUND`; em verificação: 409.
 */
export async function getMessageAttachmentUrl(conversationId, messageId, attachmentId, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findReadableConversation(conversationId, viewerId);
  const message = messages.find((item) => item.id === messageId && item.conversationId === conversation.id);
  if (!message || message.deletion || !isInPeriodsOf(message, viewerId)) throw messageNotFound();
  const attachment = message.attachments?.find((item) => item.id === attachmentId);
  if (!attachment) throw messageNotFound();
  const file = mockChatAttachmentFile(attachment.fileId);
  const status = attachmentStatusOf(file?.status);
  if (status === MESSAGE_ATTACHMENT_STATUS.REJECTED) throw messageNotFound();
  if (status === MESSAGE_ATTACHMENT_STATUS.VERIFYING) {
    throw error(409, FILE_IN_QUARANTINE, "O arquivo ainda está em verificação.");
  }

  return { url: file.readUrl, expiresAt: new Date(Date.now() + 15 * 60 * 1000).toISOString() };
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
  const page = messageWindowOf(mainMessages(conversation, viewerId), {
    mode,
    point,
    limit: pageLimit,
  });
  // SPEC-025: a busca conta como entrega até o maior `seq` devolvido.
  recordImplicitDelivery(conversation, viewerId, page.items[page.items.length - 1]?.seq ?? 0);

  return {
    items: page.items.map((item) =>
      withMockReactions(withMockViewerMarks(presentMessage(item, viewerId), viewerId), viewerId),
    ),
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
  const previousReadSeq = period.lastReadSeq ?? 0;

  if (capped > previousReadSeq) {
    period.lastReadSeq = capped;
    // SPEC-025: a leitura das mensagens entre a marca anterior e a nova.
    recordRead(conversation, viewerId, previousReadSeq, capped);
    // SPEC-028: os aparelhos de quem leu recebem o contador e o total novos.
    publishNotificationState(conversation, period, viewerId);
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

  // SPEC-027 (ADR-062): a permissão de ver o perfil restrito fica no ticket.
  registerMockRealtimeTicket(ticket, {
    userId: viewerId,
    expiresAt,
    connectionExpiresAt,
    canContactRestricted: viewerFlagsOf(context).canContact,
  });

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

/**
 * `searchChatDirectory`: colegas ativos, pelo nome, sem o próprio colaborador.
 * Cada colega traz `contactRestricted` (SPEC-023); com `excludeRestricted`, quem
 * tem perfil restrito sai antes da paginação, se quem busca não tem a permissão.
 */
export async function searchChatDirectory(
  { search, page, pageSize, excludeRestricted = false } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const term = typeof search === "string" ? search.trim() : "";

  if (hasInvalidSearchLength(term)) throw validationError("search");
  if (typeof excludeRestricted !== "boolean") throw validationError("excludeRestricted");

  const flags = viewerFlagsOf(context);
  const normalizedTerm = normalizeSearchValue(term);
  const matches = [...members.values()]
    .filter((member) => member.status === "active" && member.id !== viewerId)
    .filter((member) => !normalizedTerm || normalizeSearchValue(member.name).includes(normalizedTerm))
    .filter((member) => !excludeRestricted || !blocksNewContact(flags, member.id))
    .sort((a, b) => collator.compare(a.name, b.name));
  const result = paginateByPage(matches, { page, pageSize });

  return {
    items: result.items.map((member) => ({
      ...profileOf(member.id),
      contactRestricted: blocksNewContact(flags, member.id),
    })),
    pagination: result.pagination,
  };
}

// --- Solicitações (SPEC-023) -------------------------------------------------------

/** A conversa 1 pra 1 de quem pergunta; grupo e canal recebem 409. */
function findDirectForRequest(conversationId, viewerId) {
  const conversation = findVisibleConversation(conversationId, viewerId);
  if (conversation.type !== CONVERSATION_TYPE.DIRECT) throw actionNotAllowed();

  return { conversation, period: currentPeriod(conversation.id, viewerId) };
}

/** `ConversationRequest`. */
function presentRequest(conversation, period) {
  const senderId = counterpartIdOf(conversation, period.userId);
  const first = messages.find(
    (item) => item.conversationId === conversation.id && item.seq === period.requestFirstSeq,
  );

  return {
    conversationId: conversation.id,
    status: period.requestStatus,
    sender: profileOf(senderId),
    requestedAt: first?.createdAt ?? conversation.createdAt,
    lastActivityAt: conversation.lastActivityAt,
    excerpt: Array.from(first?.deletion ? "" : plainText(first?.body ?? ""))
      .slice(0, CHAT_REQUEST_EXCERPT_MAX_LENGTH)
      .join(""),
  };
}

function requestsIn(viewerId, status) {
  return conversations
    .filter((conversation) => conversation.type === CONVERSATION_TYPE.DIRECT)
    .filter((conversation) => conversation.lastMessageAt)
    .map((conversation) => ({ conversation, period: currentPeriod(conversation.id, viewerId) }))
    .filter(({ period }) => period?.requestStatus === status && period.requestFirstSeq);
}

/**
 * `listConversationRequests`: Solicitações (`inbox`) ou Solicitações
 * Arquivadas (`archived`), da atividade mais recente, com busca pelo nome de
 * quem enviou e filtro pelo tipo da propriedade dele.
 */
export async function listConversationRequests(
  { folder = REQUEST_FOLDER.INBOX, search, propertyType, cursor, limit } = {},
  context = {},
) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const term = typeof search === "string" ? search.trim() : "";

  if (!Object.values(REQUEST_FOLDER).includes(folder)) throw validationError("folder");
  if (hasInvalidSearchLength(term)) throw validationError("search");
  if (propertyType !== undefined && !Object.values(PROPERTY_TYPE).includes(propertyType)) {
    throw validationError("propertyType");
  }

  const status = folder === REQUEST_FOLDER.ARCHIVED ? REQUEST_STATUS.ARCHIVED : REQUEST_STATUS.PENDING;
  const normalizedTerm = normalizeSearchValue(term);
  const items = requestsIn(viewerId, status)
    .map(({ conversation, period }) => ({
      id: conversation.id,
      conversation,
      period,
      sender: members.get(counterpartIdOf(conversation, viewerId)),
    }))
    .filter(({ sender }) => !normalizedTerm || normalizeSearchValue(sender?.name).includes(normalizedTerm))
    .filter(
      ({ sender }) =>
        !propertyType || (sender?.propertyId && propertyTypeOf(sender.propertyId) === propertyType),
    );
  const page = paginateByCursor(items, (item) => item.conversation.lastActivityAt, {
    cursor,
    limit,
  });

  return {
    items: page.items.map(({ conversation, period }) => presentRequest(conversation, period)),
    nextCursor: page.nextCursor,
  };
}

/** `getConversationRequestsSummary`: `pendingCount`, sem as arquivadas. */
export async function getConversationRequestsSummary(context = {}) {
  await mockLatency();

  return { pendingCount: requestsIn(viewerIdOf(context), REQUEST_STATUS.PENDING).length };
}

/** `acceptConversationRequest`: qualquer estado vira aceito; idempotente. */
export async function acceptConversationRequest(conversationId, context = {}) {
  await mockLatency();
  const { conversation, period } = findDirectForRequest(conversationId, viewerIdOf(context));

  if (period.requestStatus !== "accepted") {
    setRequestStatus(period, "accepted");
    // O aceite grava a leitura do que a pessoa já tinha lido (SPEC-025, D4).
    recordRead(conversation, period.userId, 0, period.lastReadSeq ?? 0);
  }
  recordContinuation(period, viewerFlagsOf(context));

  return null;
}

/** `archiveConversationRequest`: de `pending` ou `deleted`; a conversa aceita recebe 409. */
export async function archiveConversationRequest(conversationId, context = {}) {
  await mockLatency();
  const { period } = findDirectForRequest(conversationId, viewerIdOf(context));

  if (period.requestStatus === REQUEST_STATUS.ARCHIVED) return null;
  if (period.requestStatus === "accepted") throw actionNotAllowed();
  setRequestStatus(period, REQUEST_STATUS.ARCHIVED);

  return null;
}

/** `deleteConversationRequest`: de `pending` ou `archived`; nada é apagado. */
export async function deleteConversationRequest(conversationId, context = {}) {
  await mockLatency();
  const { period } = findDirectForRequest(conversationId, viewerIdOf(context));

  if (period.requestStatus === REQUEST_STATUS.DELETED) return null;
  if (period.requestStatus === "accepted") throw actionNotAllowed();
  setRequestStatus(period, REQUEST_STATUS.DELETED);

  return null;
}

/** `authorizeConversationContinuation`: só quem tem perfil restrito; idempotente. */
export async function authorizeConversationContinuation(conversationId, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);

  if (!viewerFlagsOf(context).restricted) {
    throw forbidden(PERMISSIONS.CHAT_RESTRICTED_PROFILE_APPLY);
  }
  if (conversation.type !== CONVERSATION_TYPE.DIRECT) throw actionNotAllowed();
  recordContinuation(currentPeriod(conversation.id, viewerId), { restricted: true });

  return null;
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
  // SPEC-030: a resposta em thread excluída continua na thread.
  if (message.threadRootId) presented.threadRootId = message.threadRootId;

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
  if ((message.kind ?? MESSAGE_KIND.TEXT) !== MESSAGE_KIND.TEXT) throw kindNotEditable();
  if (!isWithinEditWindow(message)) throw messageWindowExpired();
  if (message.body === text) return presentMessage(message, viewerId);
  // SPEC-030: as menções do texto novo; ausentes, a mensagem fica sem menção.
  const checkedMentions = readMentions(input.mentions, text, conversation, viewerId);

  message.body = text;
  if (checkedMentions) message.mentions = checkedMentions;
  else delete message.mentions;
  message.editedAt = nowIso();
  message.linkPreviewId = editMockLinkPreview(message.linkPreviewId, previewChoice, {
    messageId: message.id,
    authorId: viewerId,
    body: text,
  });
  publishMessageUpdated(message);
  // SPEC-034 (T069): a fixada, a favorita e a categorizada mostram o texto novo.
  await syncMockSavedMessage(presentMessage(message, viewerId), context);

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
  // SPEC-034 (T068): a excluída sai das fixadas, das favoritas e das categorias.
  await syncMockSavedMessage(presentMessage(message, viewerId), context);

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

// Ainda não aceitou a conversa 1 pra 1: pela marca dos testes ou pelo estado
// da solicitação da SPEC-023 (`pending`, `archived` ou `deleted`; DEC-015 q3).
function isPendingRequest(conversationId, userId) {
  if (pendingRequests.has(`${conversationId}|${userId}`)) return true;

  const status = currentPeriod(conversationId, userId)?.requestStatus;
  return Boolean(status) && status !== "accepted";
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

  // Só as do período vigente (decisão D7): `visibleMessages` traz também as dos
  // períodos anteriores (SPEC-026).
  return visibleMessages(conversation, userId).filter(
    (item) =>
      item.createdAt >= period.joinedAt &&
      item.authorId !== userId &&
      !item.deletion &&
      item.seq > fromSeq &&
      item.seq <= toSeq,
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
        // Em Solicitações, só a entrega (decisão D4).
        const read = isPendingRequest(period.conversationId, period.userId) ? {} : { readAt: at };
        receipts.set(receiptKey(message.id, period.userId), { deliveredAt: at, ...read });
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

// --- SPEC-028: não lidas e silêncio ---------------------------------------------
//
// `unreadCount` é o que passa da marca de leitura entre as mensagens que a
// pessoa vê; `getChatUnreadSummary` soma as conversas da lista principal de que
// ela participa hoje, sem as silenciadas (as Solicitações já ficam fora da
// lista). O silêncio é contado pelo relógio do mock e, vencido, só deixa de
// valer (pesquisa, R1). Ler, silenciar e tirar o silêncio mandam
// `notificationState.updated` só às conexões da própria pessoa (R3).

const MUTE_DURATION_MS = Object.freeze({
  [MUTE_DURATION.EIGHT_HOURS]: 8 * 60 * 60 * 1000,
  [MUTE_DURATION.ONE_WEEK]: 7 * 24 * 60 * 60 * 1000,
});

function unreadCountFor(conversation, period, viewerId) {
  const lastReadSeq = period.lastReadSeq ?? 0;

  return visibleMessages(conversation, viewerId).filter((item) => item.seq > lastReadSeq).length;
}

/** O silêncio do período, se vale agora; senão, `null`. */
function activeMuteOf(period) {
  const mute = period ? mutes.get(period) : null;
  if (!mute) return null;
  if (mute.duration !== MUTE_DURATION.ALWAYS && Date.parse(mute.until) <= Date.now()) return null;

  return mute;
}

/** `{ mute }` para espalhar na resposta, ou nada sem silêncio vigente. */
function presentMuteOf(period) {
  const mute = activeMuteOf(period);

  return mute ? { mute: { ...mute } } : {};
}

function unreadTotalOf(viewerId) {
  return conversations.reduce((total, conversation) => {
    const period = currentPeriod(conversation.id, viewerId);
    if (!period || !isListed(conversation, viewerId) || activeMuteOf(period)) return total;

    return total + unreadCountFor(conversation, period, viewerId);
  }, 0);
}

function publishNotificationState(conversation, period, viewerId) {
  const data = {
    conversationId: conversation.id,
    unreadCount: unreadCountFor(conversation, period, viewerId),
    lastReadSeq: period.lastReadSeq ?? 0,
    ...presentMuteOf(period),
    unreadTotal: unreadTotalOf(viewerId),
  };

  publishMockRealtimeEvent(
    [viewerId],
    buildMockRealtimeEvent(REALTIME_EVENT.NOTIFICATION_STATE_UPDATED, data),
  );
}

/** `getChatUnreadSummary`: `{ unreadTotal }`. */
export async function getChatUnreadSummary(context = {}) {
  await mockLatency();

  return { unreadTotal: unreadTotalOf(viewerIdOf(context)) };
}

/** `muteConversation`: grava ou substitui o silêncio e devolve `ConversationMute`. */
export async function muteConversation(conversationId, { duration } = {}, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  if (!Object.values(MUTE_DURATION).includes(duration)) throw validationError("duration");

  const conversation = findVisibleConversation(conversationId, viewerId);

  const period = currentPeriod(conversation.id, viewerId);
  const mute =
    duration === MUTE_DURATION.ALWAYS
      ? { duration }
      : { duration, until: new Date(Date.now() + MUTE_DURATION_MS[duration]).toISOString() };
  mutes.set(period, mute);
  publishNotificationState(conversation, period, viewerId);

  return { ...mute };
}

/** `unmuteConversation`: sem corpo (HTTP 204), também sem silêncio vigente. */
export async function unmuteConversation(conversationId, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);
  const period = currentPeriod(conversation.id, viewerId);

  mutes.delete(period);
  publishNotificationState(conversation, period, viewerId);

  return null;
}

resetChatMock();

// --- SPEC-030 (história 5): aviso de tarefa criada e mensagem de origem -----------

/**
 * Grava o aviso "Fulano criou a tarefa X" para `publishTaskNotice` (T076), já com a
 * tarefa conferida pelo mock do aviso. Um aviso por tarefa e conversa: a repetição
 * devolve o já gravado com `created: false`. A conversa só leitura, ou em que a
 * pessoa não publica, recusa com HTTP 409, como no envio.
 */
export function appendMockTaskNotice(conversationId, task, context = {}) {
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);
  const existing = messages.find(
    (item) => item.conversationId === conversation.id && item.task?.taskId === task.taskId,
  );
  if (existing) return { message: presentMessage(existing, viewerId), created: false };

  const period = currentPeriod(conversation.id, viewerId);
  try {
    requireCanSend(conversation, period, viewerId, context);
  } catch (caught) {
    if (caught?.status === 403) throw actionNotAllowed();
    throw caught;
  }
  const message = writeMessage(
    conversation,
    viewerId,
    null,
    `task-notice-${conversation.id}-${task.taskId}`,
    viewerFlagsOf(context),
    null,
    null,
    { task: { taskId: task.taskId, title: task.title } },
  );

  return { message: presentMessage(message, viewerId), created: true };
}

/**
 * O aviso já publicado da tarefa na conversa, como quem pergunta o vê, ou `null`. A
 * conversa precisa existir para ele (`publishTaskNotice` confere antes da tarefa).
 */
export function mockTaskNoticeOf(conversationId, taskId, context = {}) {
  const viewerId = viewerIdOf(context);
  const conversation = findVisibleConversation(conversationId, viewerId);
  const existing = messages.find(
    (item) => item.conversationId === conversation.id && item.task?.taskId === taskId,
  );

  return existing ? presentMessage(existing, viewerId) : null;
}

/**
 * `getMessageReference` (T076, N10): se a mensagem existe para quem pergunta e em
 * que situação, sem o conteúdo. Fora dos períodos dele, de outra conversa ou
 * inexistente: HTTP 404.
 */
export async function getMessageReference(conversationId, messageId, context = {}) {
  await mockLatency();
  const viewerId = viewerIdOf(context);
  const conversation = findReadableConversation(conversationId, viewerId);
  const message = visibleMessages(conversation, viewerId).find(
    (item) => item.id === String(messageId ?? ""),
  );
  if (!message) throw messageNotFound();

  let state = MESSAGE_REFERENCE_STATE.AVAILABLE;
  if (message.deletion) {
    state =
      message.deletion.by === MESSAGE_DELETION_BY.MODERATION
        ? MESSAGE_REFERENCE_STATE.REMOVED
        : MESSAGE_REFERENCE_STATE.DELETED;
  }

  return { conversationId: conversation.id, messageId: message.id, seq: message.seq, state };
}
