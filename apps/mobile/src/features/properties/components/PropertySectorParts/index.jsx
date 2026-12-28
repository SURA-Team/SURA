import { useEffect } from "react";
import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

const SAVED_NOTICE_DURATION = 4000;

/**
 * Aviso lilás das telas do setor na propriedade (frame "Aviso" do PROP 09.04 e
 * do PROP 09.19) e do cadastro da propriedade (PROP 05.02): ícone de informação e
 * texto em 13, os dois em roxo escuro.
 */
export function SectorInfoNote({ message, style }) {
  return (
    <View style={[styles.note, style]}>
      <Icon color={colors.brand.deep} name="info" size={20} />
      <Text style={styles.noteText}>{message}</Text>
    </View>
  );
}

/**
 * Aviso flutuante do PROP 09.23 ("Aviso flutuante"), que some sozinho. Quem usa
 * guarda a mensagem e a apaga em `onHide`. `style` ajusta a posição, como acima da
 * barra de exportação do histórico (PROP 09.34).
 */
export function SectorSavedNotice({ message, onHide, style }) {
  useEffect(() => {
    if (!message) return undefined;

    const timer = setTimeout(() => onHide?.(), SAVED_NOTICE_DURATION);

    return () => clearTimeout(timer);
  }, [message, onHide]);

  if (!message) return null;

  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole="alert"
      pointerEvents="none"
      style={[styles.saved, style]}
    >
      <Icon color={SAVED_ICON} name="check-circle" size={20} />
      <Text style={styles.savedText}>{message}</Text>
    </View>
  );
}

// Verde do ícone do aviso flutuante do PROP 09.23, que não está na paleta.
const SAVED_ICON = "#7FD8A2";

const styles = StyleSheet.create({
  note: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingVertical: 12,
    paddingHorizontal: 14,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  noteText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.brand.deep,
  },
  saved: {
    position: "absolute",
    left: 16,
    right: 16,
    bottom: 36,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingVertical: 12,
    paddingHorizontal: 14,
    borderRadius: 12,
    backgroundColor: colors.palette.grey[900],
    shadowColor: "#121A26",
    shadowOpacity: 0.18,
    shadowRadius: 16,
    shadowOffset: { width: 0, height: 6 },
    elevation: 6,
  },
  savedText: {
    flex: 1,
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.medium,
    color: colors.surface.default,
  },
});
