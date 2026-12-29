import {
  CHAT_ERROR_CODES,
  CHAT_SEARCH_MAX_LENGTH,
  CHAT_SEARCH_MIN_LENGTH,
} from "@/services/chat/chat-types";
import { LOAD_FAILURE, loadFailureOf } from "./conversation-presentation";

// Modelo da tela "Nova conversa" (SPEC-022, história 1): quando a busca de
// colegas vai ao servidor e o que a tela mostra quando a conversa não abre.
//
// Quem pode conversar com quem é regra do Serviço de Chat
// (`openDirectConversation`); o aplicativo só traduz a recusa em mensagem
// (constituição, princípio VIII).

export { CHAT_SEARCH_MAX_LENGTH, CHAT_SEARCH_MIN_LENGTH };

/**
 * A busca só vai ao servidor com 2 caracteres ou mais, sem os espaços das
 * pontas, como o parâmetro `search` do contrato exige. Um emoji conta como 1.
 */
export function isSearchable(term) {
  return typeof term === "string" && Array.from(term.trim()).length >= CHAT_SEARCH_MIN_LENGTH;
}

/** Motivo de a conversa não ter aberto. */
export const OPEN_FAILURE = Object.freeze({
  OFFLINE: "offline",
  USER_UNAVAILABLE: "user-unavailable",
  NOT_ALLOWED: "not-allowed",
  ERROR: "error",
});

/**
 * Motivo da recusa de `openDirectConversation`: sem conexão quando o pedido
 * não chegou ao servidor; colega inativo, inexistente ou ainda não ativo pelo
 * `CONVERSATION_USER_UNAVAILABLE` (DEC-007 q2, cenário 1.4); colaborador
 * autenticado que não está ativo pelo `CONVERSATION_ACTION_NOT_ALLOWED`; os
 * demais, erro.
 */
export function openFailureOf(error) {
  if (!error) return null;
  if (loadFailureOf(error) === LOAD_FAILURE.OFFLINE) return OPEN_FAILURE.OFFLINE;
  if (error.code === CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE) {
    return OPEN_FAILURE.USER_UNAVAILABLE;
  }
  if (error.code === CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED) {
    return OPEN_FAILURE.NOT_ALLOWED;
  }

  return OPEN_FAILURE.ERROR;
}

/** Título e frase do aviso para cada motivo. `name` é o nome do colega tocado. */
export function openFailureNoticeOf(failure, name) {
  switch (failure) {
    case OPEN_FAILURE.OFFLINE:
      return {
        title: "Sem conexão",
        description: "Não é possível iniciar uma conversa sem internet. Tente de novo quando a conexão voltar.",
      };
    case OPEN_FAILURE.USER_UNAVAILABLE:
      return {
        title: "Não é possível iniciar esta conversa",
        description: `${name?.trim() || "Esta pessoa"} não está disponível para conversas. O cadastro pode ter sido inativado.`,
      };
    case OPEN_FAILURE.NOT_ALLOWED:
      return {
        title: "Não é possível iniciar conversas",
        description: "Seu acesso ao Chat ainda não está ativo.",
      };
    case OPEN_FAILURE.ERROR:
      return {
        title: "Não foi possível abrir a conversa",
        description: "Tente novamente em alguns instantes.",
      };
    default:
      return null;
  }
}
