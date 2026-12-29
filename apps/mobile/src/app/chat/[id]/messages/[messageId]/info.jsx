import { useLocalSearchParams } from "expo-router";
import { ScrollView, StyleSheet, View } from "react-native";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import MessageInfo from "@/features/chat/components/MessageInfo";
import { rememberedMessageOf } from "@/features/chat/message-info-model";
import useMessageInfo from "@/features/chat/useMessageInfo";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { colors } from "@/theme";

function firstParam(value) {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * "Informações da mensagem" (SPEC-025, T048; CHAT 25.05, 25.06 e 25.10 a
 * 25.12): quem recebeu e quem leu a mensagem própria no grupo. Abre pela folha
 * de ações da mensagem (T047) e pelo resumo "Lida por X de Y" (T053).
 *
 * O balão no topo é o da mensagem que abriu a tela, com o status que
 * `getMessageInfo` devolve.
 */
export default function MessageInfoScreen() {
  const params = useLocalSearchParams();
  const conversationId = firstParam(params.id);
  const messageId = firstParam(params.messageId);
  const context = useServiceContext();
  const leave = useBackTo(`/chat/${encodeURIComponent(conversationId ?? "")}`);
  const { status, info, showsOfflineNotice, reload } = useMessageInfo(conversationId, messageId, context);
  const remembered = rememberedMessageOf(messageId);
  const message =
    remembered && info?.deliveryStatus ? { ...remembered, deliveryStatus: info.deliveryStatus } : remembered;

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar à conversa"
          onBack={leave}
          title="Informações da mensagem"
        />
        <MessageInfo
          info={info}
          message={message}
          onRetry={reload}
          showsOfflineNotice={showsOfflineNotice}
          status={status}
        />
      </ScrollView>
    </View>
  );
}

// Valores do CHAT 25.05 ("Conteúdo").
const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 11,
    paddingBottom: 24,
    gap: 16,
  },
});
