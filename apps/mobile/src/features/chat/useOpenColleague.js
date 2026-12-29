import { router, useFocusEffect } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { openDirectConversation } from "@/services/chat/chat-service";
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
 * @param {{ roles?: string[], userId?: string }} context quem abre; só o mock o usa.
 * @param {{ onOpen: (conversation: object) => void, onUnavailable: () => void }} handlers
 *   `onOpen` leva à conversa, se a pessoa ainda está na tela; `onUnavailable` refaz a busca
 *   quando o colega deixou de estar disponível, e o resultado novo já não o mostra.
 */
export default function useOpenColleague(context, { onOpen, onUnavailable }) {
  const [openingId, setOpeningId] = useState(null);
  const [failed, setFailed] = useState(null);
  const isFocusedRef = useRef(false);

  // O colega tocado fica marcado até a conversa tomar a tela.
  useFocusEffect(
    useCallback(() => {
      isFocusedRef.current = true;

      return () => {
        isFocusedRef.current = false;
        setOpeningId(null);
      };
    }, []),
  );

  const isOfflineBlocked = failed?.failure === OPEN_FAILURE.OFFLINE;

  async function openWith(profile) {
    if (openingId || isOfflineBlocked) return;

    // Pessoa de perfil restrito, sem a permissão: o aviso, sem criar conversa
    // (SPEC-023, cenário 2.1; CHAT 23.15). O servidor recusaria com 403.
    if (profile.contactRestricted) {
      router.push(`/chat/restricted?profile=${encodeURIComponent(JSON.stringify(profile))}`);
      return;
    }

    setOpeningId(profile.id);
    setFailed(null);

    try {
      const conversation = await openDirectConversation({ userId: profile.id }, context);
      if (isFocusedRef.current) onOpen(conversation);
    } catch (caught) {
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
