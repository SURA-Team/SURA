import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

// O link tem 19 de altura; a área de toque chega aos 44.
const RETRY_HIT_SLOP = { top: 13, bottom: 13, left: 8, right: 8 };

/**
 * Faixa de "Sem internet" acima de um formulário que não foi enviado (USR 15.35
 * e 15.55). O texto diz o que não foi enviado e o que continua na tela.
 *
 * @param {string} message texto completo, como "Sem internet. O convite não foi
 *   enviado. O que você preencheu continua aqui.".
 * @param {() => void} onRetry repete o envio com os dados da tela.
 */
export default function OfflineRetryBanner({ message, onRetry, style }) {
  return (
    <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={[styles.banner, style]}>
      <Icon color={colors.text.onBrand} name="wifi-off" size={20} />
      <View style={styles.texts}>
        <Text style={styles.message}>{message}</Text>
        <Pressable
          accessibilityRole="button"
          hitSlop={RETRY_HIT_SLOP}
          onPress={onRetry}
          style={({ pressed }) => [styles.retry, pressed && styles.pressed]}
        >
          <Text style={styles.retryText}>Tentar novamente</Text>
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.grey[600],
  },
  texts: { flex: 1, gap: 4 },
  message: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.onBrand,
  },
  retry: { alignSelf: "flex-start" },
  retryText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.onBrand,
  },
  pressed: { opacity: 0.72 },
});
