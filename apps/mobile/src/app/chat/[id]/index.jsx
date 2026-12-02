import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { FloatingNotice } from "@/features/chat/components/ChatParts";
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
import { CREATE_KIND, hasParticipantHistory, historyNoticesOf } from "@/features/chat/group-model";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { getConversation, listConversationHistory } from "@/services/chat/chat-service";
import { colors, fontVariants, typography } from "@/theme";

// Aviso de quem acabou de criar o grupo ou o canal (CHAT 22.10).
const CREATED_NOTICES = Object.freeze({
  [CREATE_KIND.GROUP]: "Grupo criado. Os participantes já podem conversar.",
  [CREATE_KIND.CHANNEL]: "Canal criado. Os participantes já podem ler as mensagens.",
});

/**
 * Conversa (SPEC-022, história 2; CHAT 22.10, 22.18 a 22.20, 22.25 e 22.28):
 * cabeçalho, área das mensagens e, no rodapé, o campo de escrever ou o aviso
 * com o cadeado.
 *
 * O campo de escrever aparece só com `viewer.canPublish` e sem `readOnly`; no
 * lugar dele, o aviso diz por que a pessoa só lê. As duas decisões são do
 * Serviço de Chat; a tela só as mostra (princípio VIII). As mensagens e o envio
 * são da SPEC-024.
 *
 * No grupo e no canal manual, o cabeçalho abre o detalhe (participantes, dono e
 * ações), e a área das mensagens mostra os avisos do histórico da conversa
 * (`listConversationHistory`): a criação, quem foi adicionado e quem saiu
 * (cenário 3.5, CHAT 22.10 e 22.28). Uma falha no histórico não impede a
 * leitura da conversa: os avisos só não aparecem. Logo depois da criação
 * (`?created=group|channel`), o aviso flutuante confirma que deu certo.
 */
export default function ConversationScreen() {
  const { id, created } = useLocalSearchParams();
  const conversationId = Array.isArray(id) ? id[0] : id;
  const createdKind = Array.isArray(created) ? created[0] : created;
  const context = useServiceContext();
  const leave = useBackTo("/chat");
  const [createdNotice, setCreatedNotice] = useState(CREATED_NOTICES[createdKind] ?? null);
  const hideCreatedNotice = useCallback(() => setCreatedNotice(null), []);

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

  const { canWrite, lockNotice } = composerStateOf(conversation);
  const notices = showsHistory
    ? historyNoticesOf(history?.items, conversation, new Date(), context.userId)
    : [];
  // O detalhe existe para grupos e canais; a conversa 1 pra 1 não tem.
  const openDetails =
    conversationKindOf(conversation) === CONVERSATION_KIND.DIRECT
      ? undefined
      : () => router.push(`/chat/${encodeURIComponent(conversationId)}/details`);

  return (
    <View style={styles.screen}>
      <ConversationHeader conversation={conversation} onBack={leave} onOpenDetails={openDetails} />
      <View style={styles.body}>
        <MessageArea notices={notices} />
        <FloatingNotice message={createdNotice} onHide={hideCreatedNotice} />
      </View>
      {lockNotice ? (
        <View accessibilityLiveRegion="polite" style={styles.lock}>
          <Icon color={colors.icon.muted} name="lock" size={18} />
          <Text style={styles.lockText}>{lockNotice}</Text>
        </View>
      ) : null}
      {canWrite ? <Composer /> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  body: { flex: 1 },
  stateContent: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    padding: 16,
  },
  // Aviso no lugar do campo de escrever (CHAT 22.18).
  lock: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  lockText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.secondary,
  },
});
