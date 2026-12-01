import { router, useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import Composer from "@/features/chat/components/Composer";
import ConversationHeader, {
  ConversationHeaderPlaceholder,
} from "@/features/chat/components/ConversationHeader";
import MessageArea from "@/features/chat/components/MessageArea";
import {
  composerStateOf,
  CONVERSATION_KIND,
  conversationKindOf,
  loadFailureOf,
} from "@/features/chat/conversation-presentation";
import { hasParticipantHistory, historyNoticesOf } from "@/features/chat/group-model";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { getConversation, listConversationHistory } from "@/services/chat/chat-service";
import { colors } from "@/theme";

/**
 * Conversa (SPEC-022, história 2; CHAT 22.18 e 22.19): cabeçalho, área das
 * mensagens e, no rodapé, o campo de escrever ou o aviso de só leitura.
 *
 * O campo de escrever aparece só com `viewer.canPublish`, e o aviso, com
 * `readOnly`. As duas decisões são do Serviço de Chat; a tela só as mostra
 * (princípio VIII). As mensagens e o envio são da SPEC-024.
 *
 * No grupo e no canal manual, o cabeçalho abre o detalhe (participantes, dono e
 * ações), e a área das mensagens mostra quem saiu, pelo histórico da conversa
 * (`listConversationHistory`, cenário 3.5, CHAT 22.28). Uma falha no histórico
 * não impede a leitura da conversa: os avisos só não aparecem.
 */
export default function ConversationScreen() {
  const { id } = useLocalSearchParams();
  const conversationId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const leave = useBackTo("/chat");

  // A cada foco: a participação e a publicação podem mudar enquanto a conversa
  // fica fechada (transferência, liberação no canal manual).
  const { data: conversation, error, isLoading, reload } = useServiceLoad(
    useCallback(() => getConversation(conversationId, context), [context, conversationId]),
    { onFocus: true },
  );
  const showsHistory = Boolean(conversation) && hasParticipantHistory(conversation);
  const { data: history } = useServiceLoad(
    useCallback(() => listConversationHistory(conversationId, {}, context), [context, conversationId]),
    { enabled: showsHistory, onFocus: true },
  );

  if (isLoading || error || !conversation) {
    return (
      <View style={styles.screen}>
        <ConversationHeaderPlaceholder onBack={leave} />
        <ScrollView contentContainerStyle={styles.stateContent}>
          {isLoading ? (
            <SkeletonList count={3} label="Carregando conversa…" />
          ) : (
            <ChatLoadFailure
              errorTitle="Não foi possível carregar a conversa"
              failure={loadFailureOf(error)}
              onBack={leave}
              onRetry={reload}
            />
          )}
        </ScrollView>
      </View>
    );
  }

  const { canWrite, readOnlyNotice } = composerStateOf(conversation);
  const notices = showsHistory ? historyNoticesOf(history?.items, conversation) : [];
  // O detalhe existe para grupos e canais; a conversa 1 pra 1 não tem.
  const openDetails =
    conversationKindOf(conversation) === CONVERSATION_KIND.DIRECT
      ? undefined
      : () => router.push(`/chat/${encodeURIComponent(conversationId)}/details`);

  return (
    <View style={styles.screen}>
      <ConversationHeader conversation={conversation} onBack={leave} onOpenDetails={openDetails} />
      <MessageArea notices={notices} />
      {readOnlyNotice ? (
        <View style={styles.notice}>
          <InlineAlert
            description={readOnlyNotice.description}
            title={readOnlyNotice.title}
            tone={ALERT_TONES.INFO}
          />
        </View>
      ) : null}
      {canWrite ? <Composer /> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  stateContent: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    padding: 16,
  },
  notice: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
});
