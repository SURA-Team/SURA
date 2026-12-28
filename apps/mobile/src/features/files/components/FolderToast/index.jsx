import { useEffect } from "react";
import { AccessibilityInfo, Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

const VISIBLE_MS = 5000;
// Altura da barra de ações da base (botões grandes e respiro): o aviso fica acima
// dela, como nos ARQ 02.16 e 02.26.
export const TOAST_ABOVE_ACTION_BAR = 92;

/**
 * Aviso de sucesso na base da tela, como o "Pasta "2027" criada em Contratos." do
 * ARQ 02.16, com uma ação opcional. Some sozinho e é anunciado pelo leitor de tela.
 * `bottomOffset` sobe o aviso acima da barra de ações da tela.
 */
export default function FolderToast({ message, actionLabel, onAction, onHide, bottomOffset = 12 }) {
  useEffect(() => {
    if (!message) return undefined;
    AccessibilityInfo.announceForAccessibility?.(message);
    const timer = setTimeout(() => onHide?.(), VISIBLE_MS);
    return () => clearTimeout(timer);
  }, [message, onHide]);

  if (!message) return null;

  return (
    <View accessibilityLiveRegion="polite" style={[styles.toast, { bottom: bottomOffset }]}>
      <Icon color={colors.palette.green[500]} name="check-circle" size={18} />
      <Text style={styles.text}>{message}</Text>
      {actionLabel ? (
        <Pressable accessibilityRole="button" hitSlop={8} onPress={onAction}>
          <Text style={styles.action}>{actionLabel}</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  toast: {
    position: "absolute",
    left: 16,
    right: 16,
    bottom: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 10,
    backgroundColor: colors.palette.grey[900],
  },
  text: { ...fontVariants.inter.medium, flex: 1, fontSize: 14, color: colors.text.inverse ?? "#FFFFFF" },
  action: { ...fontVariants.inter.semiBold, fontSize: 14, color: colors.palette.primary[200] },
});
