import { useContext, useState } from "react";
import { ActivityIndicator, FlatList, Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { counterpartNameOf, loadFailureOf } from "@/features/chat/conversation-presentation";
import useMessageReactionList from "@/features/chat/useMessageReactionList";
import { colors, fontVariants } from "@/theme";

const NO_INSETS = Object.freeze({ top: 0, right: 0, bottom: 0, left: 0 });

/**
 * Quem reagiu (SPEC-030, T026; cenário 1.3; CHAT 30.04): abas "Todas · N" e
 * uma por emoji, com a contagem, e a lista de pessoas com o emoji de cada uma,
 * da reação mais recente para a mais antiga. A linha de quem está vendo diz
 * "Você"; tocar nela retira a reação (a dica do rodapé do frame).
 *
 * @param {object} props
 * @param {string} props.conversationId
 * @param {{ id: string } | null} props.message `null` fecha a folha.
 * @param {string | null} [props.initialEmoji] a aba que abre; `null` abre "Todas".
 * @param {{ roles?: string[], userId?: string }} props.context
 * @param {(() => void) | undefined} props.onRemoveMine sem conexão, a linha própria não responde.
 * @param {() => void} props.onClose
 */
export default function ReactionSheet({ conversationId, message, initialEmoji = null, context, onRemoveMine, onClose }) {
  const insets = useContext(SafeAreaInsetsContext) ?? NO_INSETS;
  // A aba começa em `initialEmoji`; a tela recria a folha (`key`) a cada abertura.
  const [emoji, setEmoji] = useState(initialEmoji);
  // A contagem mudou pelo evento em tempo real com a folha aberta: busca de novo.
  const version = (message?.reactions ?? []).map((item) => `${item.emoji}${item.count}`).join();
  const list = useMessageReactionList(conversationId, message?.id ?? null, context, { emoji, version });

  const total = list.summary.reduce((sum, item) => sum + item.count, 0);
  const tabs = [{ key: "all", emoji: null, label: `Todas · ${total}` }].concat(
    list.summary.map((item) => ({ key: item.emoji, emoji: item.emoji, label: `${item.emoji} ${item.count}` })),
  );

  function renderPerson({ item }) {
    const isMine = item.user?.id === context?.userId;
    const name = isMine ? "Você" : counterpartNameOf(item.user);
    const Row = isMine && onRemoveMine ? Pressable : View;

    return (
      <Row
        accessibilityHint={isMine && onRemoveMine ? "Retira a sua reação" : undefined}
        accessibilityLabel={`${name}, ${item.emoji}`}
        accessibilityRole={isMine && onRemoveMine ? "button" : undefined}
        onPress={isMine && onRemoveMine ? onRemoveMine : undefined}
        style={styles.person}
      >
        <Avatar colored name={isMine ? name : item.user?.name} size={40} uri={item.user?.photoUrl} />
        <Text numberOfLines={1} style={styles.name}>
          {name}
        </Text>
        <Text style={styles.personEmoji}>{item.emoji}</Text>
      </Row>
    );
  }

  return (
    <Modal animationType="fade" onRequestClose={onClose} statusBarTranslucent transparent visible={Boolean(message)}>
      <View style={styles.overlay}>
        <Pressable accessible={false} onPress={onClose} style={StyleSheet.absoluteFill} />
        <View accessibilityViewIsModal style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 24) }]}>
          <View style={styles.handle} />
          <View style={styles.header}>
            <Text accessibilityRole="header" style={styles.title}>
              Reações
            </Text>
            <Pressable accessibilityLabel="Fechar" accessibilityRole="button" hitSlop={12} onPress={onClose}>
              <Icon color={colors.palette.grey[900]} name="x" size={22} />
            </Pressable>
          </View>
          <View accessibilityRole="tablist" style={styles.tabs}>
            {tabs.map((tab) => {
              const selected = tab.emoji === emoji;
              return (
                <Pressable
                  accessibilityRole="tab"
                  accessibilityState={{ selected }}
                  key={tab.key}
                  onPress={() => setEmoji(tab.emoji)}
                  style={[styles.tab, selected && styles.tabSelected]}
                >
                  <Text style={[styles.tabText, selected && styles.tabTextSelected]}>{tab.label}</Text>
                </Pressable>
              );
            })}
          </View>
          {list.status === "error" ? (
            <ChatLoadFailure
              errorTitle="Não foi possível carregar as reações"
              failure={loadFailureOf(list.error)}
              onBack={onClose}
              onRetry={list.reload}
            />
          ) : list.status === "loading" || list.status === "idle" ? (
            <ActivityIndicator color={colors.brand.primary} style={styles.loading} />
          ) : (
            <FlatList
              data={list.items}
              keyExtractor={(item) => `${item.user?.id}:${item.emoji}`}
              ListFooterComponent={
                list.status === "loadingMore" ? <ActivityIndicator color={colors.brand.primary} /> : null
              }
              onEndReached={list.loadMore}
              onEndReachedThreshold={0.5}
              renderItem={renderPerson}
              style={styles.list}
            />
          )}
          <Text style={styles.hint}>Toque na sua reação para trocar ou retirar.</Text>
        </View>
      </View>
    </Modal>
  );
}

// Valores do CHAT 30.04.
const styles = StyleSheet.create({
  overlay: { flex: 1, justifyContent: "flex-end", backgroundColor: "rgba(19, 25, 39, 0.5)" },
  sheet: {
    width: "100%",
    maxWidth: 720,
    maxHeight: "70%",
    alignSelf: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: { width: 40, height: 4, alignSelf: "center", borderRadius: 2, backgroundColor: colors.palette.grey[300] },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  title: { fontSize: 18, lineHeight: 26, ...fontVariants.inter.semiBold, color: colors.palette.grey[900] },
  tabs: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  tab: {
    minHeight: 32,
    justifyContent: "center",
    paddingHorizontal: 12,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  tabSelected: { borderColor: colors.palette.primary[600], backgroundColor: colors.palette.primary[600] },
  tabText: { fontSize: 13, lineHeight: 19, ...fontVariants.inter.semiBold, color: colors.palette.grey[700] },
  tabTextSelected: { color: colors.surface.default },
  list: { flexGrow: 0 },
  loading: { paddingVertical: 24 },
  person: { minHeight: 56, flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 8 },
  name: { flex: 1, fontSize: 16, lineHeight: 23, ...fontVariants.inter.semiBold, color: colors.palette.grey[900] },
  personEmoji: { fontSize: 20, lineHeight: 26 },
  hint: { fontSize: 13, lineHeight: 19, ...fontVariants.inter.regular, color: colors.palette.grey[500], textAlign: "center" },
});
