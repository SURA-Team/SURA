// Conversa aberta na tela agora (SPEC-024, pesquisa, R9). A lista de conversas
// marca como não lida a conversa que recebe mensagem, menos a que está aberta:
// essa o colaborador já está vendo. Fica só na memória (DEC-017 q4).

let openConversationId = null;

/**
 * Marca a conversa como aberta. Devolve a função que desfaz a marca, para o
 * `useFocusEffect` da tela da conversa.
 */
export function setOpenConversation(conversationId) {
  openConversationId = conversationId ?? null;

  return () => {
    if (openConversationId === conversationId) openConversationId = null;
  };
}

export function isConversationOpen(conversationId) {
  return openConversationId !== null && openConversationId === conversationId;
}
