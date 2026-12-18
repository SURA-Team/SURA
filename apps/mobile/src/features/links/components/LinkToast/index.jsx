import { useEffect } from "react";
import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

// Tempo do aviso na tela antes de sumir sozinho.
export const LINK_TOAST_DURATION_MS = 4000;

/**
 * Aviso escuro acima da barra de ação, com o ícone de confirmação, como
 * "Alterações salvas." e "Setor cadastrado e marcado. Salve para aplicar."
 * (VINC 08.10, 08.13, 08.32, 08.34 e 08.54; D16 da SPEC-008). A tela o
 * renderiza sobre a área de rolagem, dentro de um contêiner com `flex: 1`, e
 * o tira em `onHide`, chamado depois de `LINK_TOAST_DURATION_MS`.
 */
export default function LinkToast({ message, onHide }) {
  useEffect(() => {
    if (!message) return undefined;

    const timer = setTimeout(() => onHide?.(), LINK_TOAST_DURATION_MS);
    return () => clearTimeout(timer);
  }, [message, onHide]);

  if (!message) return null;

  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole="alert"
      pointerEvents="none"
      style={styles.toast}
      testID="link-toast"
    >
      <Icon color={colors.palette.green[500]} name="check-circle-fill" size={18} />
      <Text style={styles.text}>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  toast: {
    position: "absolute",
    left: 16,
    right: 16,
    bottom: 12,
    maxWidth: 688,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 10,
    backgroundColor: colors.palette.grey[900],
  },
  text: {
    flex: 1,
    ...fontVariants.inter.medium,
    fontSize: 14,
    lineHeight: 20,
    color: colors.text.onBrand,
  },
});
