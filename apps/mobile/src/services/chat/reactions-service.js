import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./reactions-service.api";
import * as mockImplementation from "./reactions-service.mock";

// Fachada das reações (SPEC-030, T025): as 3 operações de reação da tag
// "Reações, respostas e tarefas" do contrato `chat.openapi.yaml`, pela API ou
// pelo mock de cliente (ADR-021), com a mesma escolha de `chat-service.js`.
//
// O último argumento é o contexto de quem pergunta (`{ roles, userId }`), usado
// só pelo mock. Quem pode reagir, a validação do emoji e a troca da reação
// anterior valem no servidor (constituição, princípio VIII).
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/** `setMessageReaction`. Devolve a `Message` como o colaborador a vê, com `reactions`. */
export async function setMessageReaction(conversationId, messageId, emoji, context = {}) {
  return implementation().setMessageReaction(conversationId, messageId, emoji, context);
}

/** `removeMessageReaction`. Sem retorno (HTTP 204), também sem reação. */
export async function removeMessageReaction(conversationId, messageId, context = {}) {
  return implementation().removeMessageReaction(conversationId, messageId, context);
}

/** `listMessageReactions`. `params`: `{ emoji?, cursor?, limit? }`. `{ summary, items, nextCursor }`. */
export async function listMessageReactions(conversationId, messageId, params = {}, context = {}) {
  return implementation().listMessageReactions(conversationId, messageId, params, context);
}

export { REACTIONS_REALTIME_EVENT } from "./chat-types";
