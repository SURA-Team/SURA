import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import {
  describeConversation,
  participantsLabelOf,
} from "@/features/chat/conversation-presentation";
import { colors, fontVariants, typography } from "@/theme";

/**
 * `Chat / Cabeçalho da conversa`: voltar, ícone ou avatar, nome e, abaixo, o
 * tipo com o cargo e a propriedade do colega (1 pra 1) ou a quantidade de
 * participantes (grupos e canais).
 *
 * Com `onOpenDetails`, o nome abre o detalhe do grupo ou canal (participantes,
 * dono e ações, CHAT 22.11 a 22.14).
 */
export default function ConversationHeader({ conversation, onBack, onOpenDetails }) {
  const presentation = describeConversation(conversation);
  const subtitle = [
    presentation.typeLabel,
    presentation.detail || participantsLabelOf(conversation),
  ]
    .filter(Boolean)
    .join(" • ");

  return (
    <View style={styles.header}>
      <Pressable
        accessibilityLabel="Voltar às conversas"
        accessibilityRole="button"
        hitSlop={10}
        onPress={onBack}
        style={({ pressed }) => [styles.back, pressed && styles.pressed]}
      >
        <Icon color={colors.brand.primary} name="arrow-left" size={22} />
      </Pressable>
      {onOpenDetails ? (
        <Pressable
          accessibilityHint="Abre os participantes e as opções da conversa"
          accessibilityLabel={`${presentation.title}, ${subtitle}`}
          accessibilityRole="button"
          onPress={onOpenDetails}
          style={({ pressed }) => [styles.identity, pressed && styles.pressed]}
        >
          <ConversationIcon presentation={presentation} size={40} />
          <View style={styles.texts}>
            <Text numberOfLines={1} style={styles.title}>
              {presentation.title}
            </Text>
            <Text numberOfLines={1} style={styles.subtitle}>
              {subtitle}
            </Text>
          </View>
          <Icon color={colors.icon.muted} name="chevron-right" size={18} />
        </Pressable>
      ) : (
        <View style={styles.identity}>
          <ConversationIcon presentation={presentation} size={40} />
          <View style={styles.texts}>
            <Text accessibilityRole="header" numberOfLines={1} style={styles.title}>
              {presentation.title}
            </Text>
            <Text numberOfLines={1} style={styles.subtitle}>
              {subtitle}
            </Text>
          </View>
        </View>
      )}
    </View>
  );
}

/** Cabeçalho enquanto a conversa carrega ou falha: só o voltar. */
export function ConversationHeaderPlaceholder({ onBack }) {
  return (
    <View style={styles.header}>
      <Pressable
        accessibilityLabel="Voltar às conversas"
        accessibilityRole="button"
        hitSlop={10}
        onPress={onBack}
        style={({ pressed }) => [styles.back, pressed && styles.pressed]}
      >
        <Icon color={colors.brand.primary} name="arrow-left" size={22} />
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  header: {
    minHeight: 64,
    paddingHorizontal: 16,
    paddingVertical: 10,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderBottomWidth: 1,
    borderBottomColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  back: {
    width: 36,
    height: 36,
    alignItems: "center",
    justifyContent: "center",
  },
  pressed: { opacity: 0.72 },
  identity: { flex: 1, minWidth: 0, flexDirection: "row", alignItems: "center", gap: 12 },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  title: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.heading,
  },
  subtitle: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
});
