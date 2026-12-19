import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./search-service.api";
import * as mockImplementation from "./search-service.mock";

// Fachada da busca no histórico (SPEC-033): as 2 operações da tag "Busca" do
// contrato `chat.openapi.yaml` 0.6.0, pela API ou pelo mock de cliente
// (ADR-021), com a mesma escolha de `saved-messages-service.js`.
//
// O último argumento é o contexto de quem pergunta (`{ roles, userId }`), usado
// só pelo mock. O alcance da busca (DEC-017 q2), a regra do texto e a
// validação ficam no servidor (constituição, princípio VIII): o aparelho só
// evita chamar com menos de 2 caracteres.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/**
 * `searchMessages`. `params`: `{ q?, senderId?, createdFrom?, createdTo?,
 * conversationId?, categoryId?, cursor?, limit? }`. Devolve `{ items,
 * nextCursor }`, com itens `MessageSearchResult`.
 */
export async function searchMessages(params = {}, context = {}) {
  return implementation().searchMessages(params, context);
}

/**
 * `listSearchPeople`. `params`: `{ search?, cursor?, limit? }`. Devolve
 * `{ items, nextCursor }`, com itens `ChatProfile`, pelo nome.
 */
export async function listSearchPeople(params = {}, context = {}) {
  return implementation().listSearchPeople(params, context);
}

export {
  SEARCH_EXCERPT_MAX_LENGTH,
  SEARCH_QUERY_MAX_LENGTH,
  SEARCH_QUERY_MIN_LENGTH,
  SEARCH_REQUEST_STATUS,
} from "./chat-types";
