import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { pinnedBannerLabelOf } from "@/features/chat/saved-messages-model";
import { colors, fontVariants } from "@/theme";

/**
 * Faixa das mensagens fixadas no topo da conversa (SPEC-034, T034; CHAT 34.05,
 * cenários 1.1, 1.2 e 1.6): "Fixada · 1 de 3" e o texto da fixada mais
 * recente, numa linha. Sem fixadas, não aparece.
 *
 * O toque abre a lista de fixadas (`onPress`). Ir direto até a mensagem
 * (cenário 1.4) espera o `aroundSeq` da SPEC-026 (T036).
 *
 * @param {object} props
 * @param {{ message: { id: string, body: string } }[]} props.pinnedMessages fixadas vigentes, na ordem do servidor.
 * @param {() => void} [props.onPress]
 */
export default function PinnedBanner({ pinnedMessages, onPress }) {
  const label = pinnedBannerLabelOf(pinnedMessages);
  if (!label) return null;

  const body = pinnedMessages[0]?.message?.body ?? "";

  return (
    <Pressable
      accessibilityHint="Abre as mensagens fixadas"
      accessibilityLabel={`${label}: ${body}`}
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.banner, pressed && styles.pressed]}
    >
      <View style={styles.icon}>
        <Icon color={colors.palette.primary[600]} name="pin" size={16} />
      </View>
      <View style={styles.texts}>
        <Text numberOfLines={1} style={styles.label}>
          {label}
        </Text>
        <Text numberOfLines={1} style={styles.body}>
          {body}
        </Text>
      </View>
      <Icon color={colors.palette.grey[500]} name="chevron-down" size={20} />
    </Pressable>
  );
}

// Valores do CHAT 34.05.
const styles = StyleSheet.create({
  banner: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 10,
    backgroundColor: colors.surface.default,
  },
  icon: {
    width: 32,
    height: 32,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 8,
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 2 },
  label: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  body: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[900],
  },
  pressed: { opacity: 0.72 },
});
