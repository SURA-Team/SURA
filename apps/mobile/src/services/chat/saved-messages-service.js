import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./saved-messages-service.api";
import * as mockImplementation from "./saved-messages-service.mock";

// Fachada das mensagens fixadas, favoritas e categorias (SPEC-034): as 11
// operações da tag "Mensagens fixadas e salvas" do contrato `chat.openapi.yaml`
// 0.3.0, pela API ou pelo mock de cliente (ADR-021), com a mesma escolha de
// `chat-service.js`. Fica num arquivo próprio para não dividir linhas com a
// SPEC-031 (plano, "Arquivos divididos com a SPEC-031").
//
// O último argumento é o contexto de quem pergunta (`{ roles, userId }`), usado
// só pelo mock. O aplicativo decide o que mostrar por `viewer.canPinMessages`,
// `expiresAt`, `viewerMarks` e `maxCategories`; as regras ficam no servidor
// (constituição, princípio VIII).
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/** `pinMessage`. `input`: `{ duration }`. Devolve `{ items }`, as fixadas da conversa. */
export async function pinMessage(conversationId, messageId, input, context = {}) {
  return implementation().pinMessage(conversationId, messageId, input, context);
}

/** `unpinMessage`. Sem retorno (HTTP 204). */
export async function unpinMessage(conversationId, messageId, context = {}) {
  return implementation().unpinMessage(conversationId, messageId, context);
}

/** `favoriteMessage`. Sem retorno (HTTP 204). */
export async function favoriteMessage(conversationId, messageId, context = {}) {
  return implementation().favoriteMessage(conversationId, messageId, context);
}

/** `unfavoriteMessage`. Sem retorno (HTTP 204). */
export async function unfavoriteMessage(conversationId, messageId, context = {}) {
  return implementation().unfavoriteMessage(conversationId, messageId, context);
}

/** `setMessageCategories`. `input`: `{ categoryIds }`. Sem retorno (HTTP 204). */
export async function setMessageCategories(conversationId, messageId, input, context = {}) {
  return implementation().setMessageCategories(conversationId, messageId, input, context);
}

/** `listFavoriteMessages`. `params`: `{ cursor?, limit? }`. `{ items, nextCursor, totalCount }`. */
export async function listFavoriteMessages(params = {}, context = {}) {
  return implementation().listFavoriteMessages(params, context);
}

/** `listMessageCategories`. `{ items, maxCategories }`. */
export async function listMessageCategories(context = {}) {
  return implementation().listMessageCategories(context);
}

/** `createMessageCategory`. `input`: `{ name }`. Devolve a `MessageCategory`. */
export async function createMessageCategory(input, context = {}) {
  return implementation().createMessageCategory(input, context);
}

/** `renameMessageCategory`. `input`: `{ name }`. Devolve a `MessageCategory`. */
export async function renameMessageCategory(categoryId, input, context = {}) {
  return implementation().renameMessageCategory(categoryId, input, context);
}

/** `deleteMessageCategory`. Sem retorno (HTTP 204). */
export async function deleteMessageCategory(categoryId, context = {}) {
  return implementation().deleteMessageCategory(categoryId, context);
}

/** `listCategoryMessages`. `params`: `{ cursor?, limit? }`. `{ items, nextCursor, totalCount }`. */
export async function listCategoryMessages(categoryId, params = {}, context = {}) {
  return implementation().listCategoryMessages(categoryId, params, context);
}

export {
  PIN_DURATION,
  SAVED_MESSAGES_ERROR_CODES,
  SAVED_MESSAGES_REALTIME_EVENT,
} from "./chat-types";
