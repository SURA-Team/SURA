import { useLocalSearchParams } from "expo-router";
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
import { composerStateOf, loadFailureOf } from "@/features/chat/conversation-presentation";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { getConversation } from "@/services/chat/chat-service";
import { colors } from "@/theme";

/**
 * Conversa (SPEC-022, história 2; CHAT 22.18 e 22.19): cabeçalho, área das
 * mensagens e, no rodapé, o campo de escrever ou o aviso de só leitura.
 *
 * O campo de escrever aparece só com `viewer.canPublish`, e o aviso, com
 * `readOnly`. As duas decisões são do Serviço de Chat; a tela só as mostra
 * (princípio VIII). As mensagens e o envio são da SPEC-024.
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

  return (
    <View style={styles.screen}>
      <ConversationHeader conversation={conversation} onBack={leave} />
      <MessageArea />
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
