import { useRef } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import MessageBubble from "@/features/chat/components/MessageBubble";
import { buildTimeline } from "@/features/chat/message-model";
import { colors, fontVariants, typography } from "@/theme";

// Esqueleto dos balões enquanto as mensagens carregam (CHAT 24.02): larguras
// do frame, alternando os lados.
const SKELETON_WIDTHS = Object.freeze([220, 180, 250, 140, 200]);

// Distância do fim da rolagem em que a área ainda acompanha a mensagem nova.
const STICK_TO_END_DISTANCE = 80;

/**
 * Área das mensagens da conversa. Aparece para todo participante, publique ele
 * ou não (cenário 2.6 da SPEC-022): ler é sempre possível.
 *
 * Mostra, sob a divisão de data, as mensagens no `Chat / Balão de mensagem`
 * (SPEC-024; CHAT 24.01 e 24.04), pela ordem do `seq`, e as ainda não
 * confirmadas no fim ("Enviando…", "Esperando a internet" e "Não enviada",
 * CHAT 24.06, 24.09 e 24.07). Os avisos do histórico (`{ id, icon, text,
 * occurredAt }`, CHAT 22.10 e 22.28) entram pela data e hora entre as
 * mensagens. Abre no fim e acompanha a mensagem nova enquanto o colaborador
 * estiver perto do fim.
 *
 * Carregando, os balões em esqueleto com "Carregando mensagens…" (CHAT
 * 24.02). Sem mensagens nem avisos, o estado vazio: `empty`, quando a tela
 * tem um próprio (CHAT 24.03), ou o da SPEC-022.
 *
 * A mensagem enviada daqui com a prévia do link indisponível
 * (`linkPreviewUnavailable`, os `clientMessageId` de `useConversationMessages`)
 * ganha, depois de confirmada, a nota "Sem prévia" abaixo do balão (SPEC-032,
 * CHAT 32.08).
 * O toque longo na mensagem já confirmada chama `onLongPressMessage`, que abre
 * as ações dela (SPEC-031, T022; o mesmo da SPEC-034); a pendente não tem ações.
 * A mensagem de `expiredEditMessageId` mostra abaixo do balão a recusa da
 * edição pelo prazo e "Enviar como nova mensagem" (`onSendAsNew`; CHAT 31.07),
 * com o "x" que chama `onDismissExpiredEdit`. `deletionRefusal` (`{ messageId,
 * text, onDismiss }`) põe a recusa da exclusão ou da remoção abaixo do balão
 * da mensagem (CHAT 31.12 e 31.13).
 * Com `onOpenMessageInfo` (SPEC-025, T053; CHAT 25.04), o resumo de leitura
 * abaixo da mensagem própria no grupo abre "Informações da mensagem".
 */
export default function MessageArea({
  notices = [],
  messages = [],
  pending = [],
  viewerId,
  showAuthors = false,
  isLoading = false,
  linkPreviewUnavailable = [],
  onRetry,
  empty,
  context,
  onLongPressMessage,
  expiredEditMessageId,
  onSendAsNew,
  onDismissExpiredEdit,
  deletionRefusal,
  onOpenMessageInfo,
}) {
  const scrollRef = useRef(null);
  const nearEndRef = useRef(true);
  const groups = isLoading ? [] : buildTimeline({ notices, messages, pending });
  const hasContent = groups.length > 0;

  function handleScroll({ nativeEvent }) {
    const { contentOffset, contentSize, layoutMeasurement } = nativeEvent;
    nearEndRef.current =
      contentSize.height - (contentOffset.y + layoutMeasurement.height) < STICK_TO_END_DISTANCE;
  }

  function stickToEnd() {
    if (nearEndRef.current) scrollRef.current?.scrollToEnd?.({ animated: false });
  }

  let content;
  if (isLoading) {
    content = <LoadingBubbles />;
  } else if (hasContent) {
    content = (
      <View style={styles.timeline}>
        {groups.map((group) => (
          <View key={`${group.day}-${keyOf(group.entries[0])}`} style={styles.group}>
            {group.day ? (
              <View style={styles.dayChip}>
                <Text style={styles.dayText}>{group.day}</Text>
              </View>
            ) : null}
            {group.entries.map((entry) =>
              entry.kind === "notice" ? (
                <Notice key={keyOf(entry)} notice={entry.notice} />
              ) : (
                <MessageBubble
                  canRetry={Boolean(entry.pending?.canRetry)}
                  context={context}
                  day={group.day}
                  deletionRefusal={
                    deletionRefusal && !entry.pending && entry.message?.id === deletionRefusal.messageId
                      ? deletionRefusal
                      : undefined
                  }
                  editExpired={Boolean(expiredEditMessageId) && entry.message?.id === expiredEditMessageId && !entry.pending}
                  isOwn={entry.pending ? true : entry.message.author?.id === viewerId}
                  key={keyOf(entry)}
                  linkPreviewUnavailable={
                    !entry.pending &&
                    !entry.message.linkPreview &&
                    linkPreviewUnavailable.includes(entry.message.clientMessageId)
                  }
                  message={entry.message}
                  onLongPress={
                    !entry.pending && onLongPressMessage ? () => onLongPressMessage(entry.message) : undefined
                  }
                  onDismissEditExpired={onDismissExpiredEdit}
                  onOpenInfo={
                    !entry.pending && onOpenMessageInfo ? () => onOpenMessageInfo(entry.message) : undefined
                  }
                  onRetry={entry.pending ? () => onRetry?.(entry.pending.clientMessageId) : undefined}
                  onSendAsNew={onSendAsNew}
                  showAuthor={showAuthors}
                  status={entry.status}
                />
              ),
            )}
          </View>
        ))}
      </View>
    );
  } else {
    content = empty ?? <DefaultEmpty />;
  }

  return (
    <ScrollView
      accessibilityLabel="Mensagens da conversa"
      contentContainerStyle={[styles.content, hasContent || isLoading ? styles.toBottom : styles.centered]}
      keyboardShouldPersistTaps="handled"
      onContentSizeChange={stickToEnd}
      onLayout={stickToEnd}
      onScroll={handleScroll}
      ref={scrollRef}
      scrollEventThrottle={16}
      showsVerticalScrollIndicator={false}
      style={styles.area}
    >
      {content}
    </ScrollView>
  );
}

function keyOf(entry) {
  if (entry.kind === "notice") return `notice-${entry.notice.id}`;

  return entry.pending ? `pending-${entry.pending.clientMessageId}` : `message-${entry.message.id}`;
}

function Notice({ notice }) {
  return (
    <View
      accessibilityLabel={[notice.text, notice.time].filter(Boolean).join(", ")}
      accessible
      style={styles.notice}
    >
      {notice.icon ? <Icon color={colors.icon.muted} name={notice.icon} size={16} /> : null}
      <Text style={styles.noticeText}>{notice.text}</Text>
    </View>
  );
}

function LoadingBubbles() {
  return (
    <View accessibilityLabel="Carregando mensagens…" accessible style={styles.loading}>
      {SKELETON_WIDTHS.map((width, index) => (
        <View
          key={width}
          style={[styles.skeleton, { width }, index % 2 === 0 ? styles.skeletonLeft : styles.skeletonRight]}
        />
      ))}
      <Text style={styles.loadingText}>Carregando mensagens…</Text>
    </View>
  );
}

function DefaultEmpty() {
  return (
    <View style={styles.empty}>
      <View style={styles.icon}>
        <Icon color={colors.brand.primary} name="chat" size={26} />
      </View>
      <Text style={styles.title}>Nenhuma mensagem por aqui</Text>
      <Text style={styles.description}>As mensagens desta conversa aparecem aqui.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  area: { flex: 1, backgroundColor: colors.background.default },
  content: {
    flexGrow: 1,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    padding: 12,
  },
  centered: { justifyContent: "center" },
  toBottom: { justifyContent: "flex-end" },
  timeline: { gap: 12 },
  group: { gap: 8 },
  dayChip: {
    alignSelf: "center",
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
    backgroundColor: colors.palette.brown[200],
  },
  dayText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[600],
  },
  notice: {
    alignSelf: "stretch",
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    backgroundColor: colors.palette.grey[100],
  },
  noticeText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    flexShrink: 1,
    color: colors.text.secondary,
    textAlign: "center",
  },
  loading: { gap: 8 },
  skeleton: {
    height: 52,
    borderRadius: 16,
    backgroundColor: colors.palette.grey[200],
  },
  skeletonLeft: { alignSelf: "flex-start" },
  skeletonRight: { alignSelf: "flex-end" },
  loadingText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    marginTop: 4,
    color: colors.text.muted,
    textAlign: "center",
  },
  empty: { alignItems: "center", gap: 8, paddingVertical: 32 },
  icon: {
    width: 52,
    height: 52,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 26,
    backgroundColor: colors.surface.tint,
  },
  title: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    textAlign: "center",
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
});
