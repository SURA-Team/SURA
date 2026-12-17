import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { describeConversation, loadFailureOf } from "@/features/chat/conversation-presentation";
import { messageRouteOf } from "@/features/chat/history-presentation";
import {
  pinExpiryLabelOf,
  pinnedEmptyTextOf,
  pinnedListSubtitleOf,
} from "@/features/chat/saved-messages-model";
import usePinnedMessages from "@/features/chat/usePinnedMessages";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { getConversation } from "@/services/chat/chat-service";
import { colors, fontVariants } from "@/theme";

/**
 * Mensagens fixadas da conversa (SPEC-034, T035; CHAT 34.06 e 34.07), aberta
 * pela faixa do topo e pelo "Ver mensagens fixadas" do aviso do limite.
 *
 * - Preenchida: autor, prazo ("Até 07/12", "Sempre", "Até amanhã, 09:20"),
 *   texto e, para quem pode fixar (`canPinMessages`), "Desafixar" (cenário 1.5).
 * - Vazia: "Nenhuma mensagem fixada", com quem pode fixar conforme o tipo de
 *   conversa (cenário 1.9).
 *
 * A lista vem de `usePinnedMessages`: troca pelo evento e tira a fixada que
 * vence. Tocar numa fixada volta à conversa em volta da mensagem (cenário 1.4,
 * T036): `open=message&seq`, pelo `aroundSeq` da SPEC-026.
 */
export default function PinnedMessagesScreen() {
  const { id } = useLocalSearchParams();
  const conversationId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const leave = useBackTo(`/chat/${encodeURIComponent(conversationId ?? "")}`);
  const [unpinFailed, setUnpinFailed] = useState(false);

  const { data: conversation, error, isLoading, reload } = useServiceLoad(
    useCallback(() => getConversation(conversationId, context), [context, conversationId]),
    { onFocus: true },
  );
  const pinned = usePinnedMessages(conversationId, context, { conversation });

  function openMessage(item) {
    router.dismissTo(messageRouteOf(conversationId, item.message.seq));
  }

  async function unpin(messageId) {
    setUnpinFailed(false);
    try {
      await pinned.unpin(messageId);
    } catch {
      setUnpinFailed(true);
      pinned.reload();
    }
  }

  if (isLoading || error || !conversation) {
    return (
      <View style={styles.screen}>
        <ScrollView contentContainerStyle={styles.content}>
          <PageHeading backAccessibilityLabel="Voltar à conversa" onBack={leave} title="Mensagens fixadas" />
          {error ? (
            <ChatLoadFailure
              errorTitle="Não foi possível carregar as mensagens fixadas"
              failure={loadFailureOf(error)}
              onBack={leave}
              onRetry={reload}
            />
          ) : (
            <SkeletonList count={3} label="Carregando mensagens fixadas…" />
          )}
        </ScrollView>
      </View>
    );
  }

  const { title } = describeConversation(conversation);
  const items = pinned.pinnedMessages;

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={styles.heading}>
          <PageHeading backAccessibilityLabel="Voltar à conversa" onBack={leave} title="Mensagens fixadas" />
          <Text style={styles.subtitle}>{pinnedListSubtitleOf(title, items)}</Text>
        </View>
        {unpinFailed ? (
          <InlineAlert
            description="Tente de novo em alguns instantes."
            title="Não foi possível desafixar a mensagem"
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {items.length === 0 ? (
          <View style={styles.empty}>
            <View style={styles.emptyIcon}>
              <Icon color={colors.palette.primary[600]} name="pin" size={32} />
            </View>
            <Text accessibilityRole="header" style={styles.emptyTitle}>
              Nenhuma mensagem fixada
            </Text>
            <Text style={styles.emptyText}>{pinnedEmptyTextOf(conversation)}</Text>
          </View>
        ) : (
          <>
            <View accessibilityLabel="Mensagens fixadas" style={styles.list}>
              {items.map((item, index) => (
                <PinnedRow
                  canUnpin={pinned.canPinMessages}
                  first={index === 0}
                  item={item}
                  key={item.message.id}
                  onOpen={() => openMessage(item)}
                  onUnpin={() => unpin(item.message.id)}
                />
              ))}
            </View>
            <Text style={styles.hint}>Toque em uma mensagem para ir até ela na conversa.</Text>
          </>
        )}
      </ScrollView>
    </View>
  );
}

function PinnedRow({ item, canUnpin, first, onOpen, onUnpin }) {
  const author = item.message.author?.name?.trim() || "Colega";
  const expiry = pinExpiryLabelOf(item);

  return (
    <View style={[styles.row, !first && styles.rowDivided]}>
      <Pressable
        accessibilityHint="Vai até a mensagem na conversa"
        accessibilityLabel={[author, expiry, item.message.body].filter(Boolean).join(", ")}
        accessibilityRole="button"
        onPress={onOpen}
        style={({ pressed }) => [styles.rowMain, pressed && styles.pressed]}
      >
        <Icon color={colors.palette.primary[600]} name="pin" size={20} />
        <View style={styles.rowTexts}>
          <View style={styles.rowLine}>
            <Text numberOfLines={1} style={styles.author}>
              {author}
            </Text>
            {expiry ? <Text style={styles.expiry}>{expiry}</Text> : null}
          </View>
          <Text style={styles.body}>{item.message.body}</Text>
        </View>
      </Pressable>
      {canUnpin ? (
        <Pressable
          accessibilityLabel={`Desafixar mensagem de ${author}`}
          accessibilityRole="button"
          hitSlop={8}
          onPress={onUnpin}
          style={({ pressed }) => [styles.unpin, pressed && styles.pressed]}
        >
          <Text style={styles.unpinText}>Desafixar</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

// Valores do CHAT 34.06 e 34.07.
const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    gap: 16,
    paddingHorizontal: 16,
    paddingTop: 11,
    paddingBottom: 24,
  },
  heading: { gap: 4 },
  subtitle: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  list: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderRadius: 16,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  row: { paddingVertical: 12, gap: 4 },
  rowDivided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  rowMain: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  rowTexts: { flex: 1, gap: 4 },
  rowLine: { flexDirection: "row", alignItems: "flex-start", gap: 6 },
  author: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  expiry: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  body: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  // O "Desafixar" fica sob o texto, alinhado com ele (20 do ícone + 12 de espaço).
  unpin: { alignSelf: "flex-start", marginLeft: 32 },
  unpinText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.red[700],
  },
  hint: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  empty: {
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 24,
    paddingVertical: 32,
    borderWidth: 1,
    borderRadius: 16,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  emptyIcon: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.palette.primary[50],
  },
  emptyTitle: {
    fontSize: 18,
    lineHeight: 26,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  emptyText: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  pressed: { opacity: 0.72 },
});
