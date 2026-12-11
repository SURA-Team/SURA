import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./chat-service.api";
import * as mockImplementation from "./chat-service.mock";

// Fachada do Serviço de Chat (SPEC-022): as 12 operações públicas do contrato
// `chat.openapi.yaml`, pela API ou pelo mock de cliente (ADR-021).
//
// O último argumento das operações é o contexto de quem pergunta
// (`{ roles, userId }`). No backend real ele sai do token; o mock o recebe por
// parâmetro porque não tem sessão para consultar.
//
// O aplicativo decide o que mostrar por `viewer` (`canPublish`,
// `canManageParticipants`, `canLeave`) e `readOnly`; as regras ficam no
// servidor (constituição, princípio VIII).
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/** `{ items, nextCursor }`, com itens no formato `ConversationSummary`. */
export async function listConversations(params = {}, context = {}) {
  return implementation().listConversations(params, context);
}

/** A conversa no formato `Conversation`. */
export async function getConversation(conversationId, context = {}) {
  return implementation().getConversation(conversationId, context);
}

/** `input`: `{ userId }`. Devolve a conversa 1 pra 1, existente ou criada. */
export async function openDirectConversation(input, context = {}) {
  return implementation().openDirectConversation(input, context);
}

/** `input`: `{ name, participantIds }`. */
export async function createGroup(input, context = {}) {
  return implementation().createGroup(input, context);
}

/** `input`: `{ name, participantIds, publisherIds? }`. Exige `chat.channels.create`. */
export async function createChannel(input, context = {}) {
  return implementation().createChannel(input, context);
}

/** `{ items, pagination }`, com itens no formato `Participant`. */
export async function listConversationParticipants(conversationId, params = {}, context = {}) {
  return implementation().listConversationParticipants(conversationId, params, context);
}

/** `input`: `{ userIds, canPublish? }`. Sem retorno (HTTP 204). */
export async function addConversationParticipants(conversationId, input, context = {}) {
  return implementation().addConversationParticipants(conversationId, input, context);
}

/** `input`: `{ canPublish }`. Sem retorno (HTTP 204). */
export async function updateConversationParticipant(conversationId, userId, input, context = {}) {
  return implementation().updateConversationParticipant(conversationId, userId, input, context);
}

/** Sem retorno (HTTP 204). */
export async function removeConversationParticipant(conversationId, userId, context = {}) {
  return implementation().removeConversationParticipant(conversationId, userId, context);
}

/** `input`: `{ newOwnerId? }`. Sem retorno (HTTP 204). */
export async function leaveConversation(conversationId, input = {}, context = {}) {
  return implementation().leaveConversation(conversationId, input, context);
}

/** `{ items, nextCursor }`, com itens no formato `HistoryItem`. */
export async function listConversationHistory(conversationId, params = {}, context = {}) {
  return implementation().listConversationHistory(conversationId, params, context);
}

/** `{ items, pagination }`, com itens no formato `ChatProfile`. */
export async function searchChatDirectory(params = {}, context = {}) {
  return implementation().searchChatDirectory(params, context);
}

export {
  CHANNEL_KIND,
  CHAT_ERROR_CODES,
  CONVERSATION_TYPE,
  HISTORY_ACTION,
  PARTICIPANT_ROLE,
} from "./chat-types";
