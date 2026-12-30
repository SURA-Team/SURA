import { router, useFocusEffect } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { openDirectConversation } from "@/services/chat/chat-service";
import { findConversationWith } from "./existing-conversation";
import { OPEN_FAILURE, openFailureNoticeOf, openFailureOf } from "./new-conversation-model";

/**
 * Abre a conversa 1 pra 1 com o colega tocado, em "Nova conversa" (SPEC-022, história 1) e
 * na busca da lista (AJUSTE-038).
 *
 * `openDirectConversation` devolve a conversa que já existe (200, cenário 1.3) ou a cria
 * (201). Quem pode conversar com quem é decidido pelo Serviço de Chat: a recusa vira aviso
 * (`notice`; cenário 1.4, princípio VIII). Sem conexão, os colegas ficam bloqueados
 * (`isOfflineBlocked`) até `clearFailure`.
 *
 * Com quem tem perfil restrito, para quem não tem a permissão, o toque abre a conversa que
 * já existe, como a solicitação que essa pessoa mandou (`findConversationWith`). Sem
 * nenhuma, leva à orientação (SPEC-023, cenário 2.1; CHAT 23.15).
 *
 * @param {{ roles?: string[], userId?: string }} context quem abre; só o mock o usa.
 * @param {{ onOpen: (conversation: { id: string }) => void, onUnavailable: () => void }} handlers
 *   `onOpen` leva à conversa; `onUnavailable` refaz a busca quando o colega deixou de estar
 *   disponível, e o resultado novo já não o mostra. Quem sai da tela desiste de abrir: nenhum
 *   dos dois é chamado depois, mesmo que a pessoa já tenha voltado.
 */
export default function useOpenColleague(context, { onOpen, onUnavailable }) {
  const [openingId, setOpeningId] = useState(null);
  const [failed, setFailed] = useState(null);
  // O número do último pedido: a resposta de um anterior é ignorada.
  const requestRef = useRef(0);

  // O colega tocado fica marcado até a conversa tomar a tela.
  useFocusEffect(
    useCallback(
      () => () => {
        requestRef.current += 1;
        setOpeningId(null);
      },
      [],
    ),
  );

  const isOfflineBlocked = failed?.failure === OPEN_FAILURE.OFFLINE;

  async function openWith(profile) {
    if (openingId || isOfflineBlocked) return;

    requestRef.current += 1;
    const request = requestRef.current;
    setOpeningId(profile.id);
    setFailed(null);

    try {
      const conversation = profile.contactRestricted
        ? await findConversationWith(profile, context)
        : await openDirectConversation({ userId: profile.id }, context);
      if (request !== requestRef.current) return;

      if (conversation) {
        onOpen(conversation);
        return;
      }

      setOpeningId(null);
      router.push(`/chat/restricted?profile=${encodeURIComponent(JSON.stringify(profile))}`);
    } catch (caught) {
      if (request !== requestRef.current) return;

      const failure = openFailureOf(caught);
      setFailed({ failure, name: profile.name });
      setOpeningId(null);
      if (failure === OPEN_FAILURE.USER_UNAVAILABLE) onUnavailable();
    }
  }

  return {
    openingId,
    openWith,
    isOfflineBlocked,
    notice: failed ? openFailureNoticeOf(failed.failure, failed.name) : null,
    clearFailure: () => setFailed(null),
  };
}
