import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Faixa da conversa silenciada (SPEC-028, T021; CHAT 28.07, cenário 3.6): o
 * sino cortado, "Silenciada até … Você ainda é avisado quando alguém mencionar
 * você." e "Ativar avisos", que tira o silêncio.
 *
 * @param {object} props
 * @param {string} props.text texto de `mutedBannerTextOf`.
 * @param {() => void} props.onActivate
 * @param {boolean} [props.disabled] enquanto o pedido corre.
 */
export default function MutedBanner({ text, onActivate, disabled = false }) {
  return (
    <View style={styles.wrapper}>
      <View accessibilityLiveRegion="polite" style={styles.banner}>
        <Icon color={colors.palette.primary[600]} name="bell-off" size={20} />
        <Text style={styles.text}>{text}</Text>
        <Pressable
          accessibilityLabel="Ativar avisos"
          accessibilityRole="button"
          accessibilityState={{ disabled }}
          disabled={disabled}
          hitSlop={10}
          onPress={onActivate}
          style={({ pressed }) => pressed && styles.pressed}
        >
          <Text style={styles.action}>Ativar avisos</Text>
        </Pressable>
      </View>
    </View>
  );
}

// Valores do CHAT 28.07.
const styles = StyleSheet.create({
  wrapper: { paddingHorizontal: 12, paddingVertical: 8 },
  banner: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  text: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.primary[900],
  },
  action: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.bold,
    color: colors.palette.primary[600],
  },
  pressed: { opacity: 0.72 },
});
