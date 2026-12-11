import { useEffect, useRef } from "react";
import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

// Tempo do aviso na tela antes de sumir sozinho.
export const TOAST_DURATION_MS = 4000;

/**
 * Aviso curto de sucesso no rodapé da tela: barra escura com ícone de
 * confirmação e o texto, por cima do conteúdo (CARG 07.38, "Cargo inativado.";
 * resposta da UX/UI de 2026-12-10). Some sozinho depois de `duration` e é
 * anunciado a tecnologias assistivas.
 *
 * @param {string | null} message texto do aviso; sem texto, nada aparece.
 * @param {() => void} onHide chamado quando o tempo acaba.
 * @param {number} [bottomOffset] distância do rodapé, para ficar acima de uma
 *   barra fixa.
 */
export default function Toast({
  message,
  onHide,
  duration = TOAST_DURATION_MS,
  bottomOffset = 16,
}) {
  const onHideRef = useRef(onHide);

  useEffect(() => {
    onHideRef.current = onHide;
  }, [onHide]);

  useEffect(() => {
    if (!message) return undefined;
    const timer = setTimeout(() => onHideRef.current?.(), duration);
    return () => clearTimeout(timer);
  }, [duration, message]);

  if (!message) return null;

  return (
    <View pointerEvents="box-none" style={[styles.wrapper, { bottom: bottomOffset }]}>
      <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.toast}>
        <Icon color={colors.frames.toastIcon} name="check-circle" size={20} />
        <Text style={styles.message}>{message}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    position: "absolute",
    left: 16,
    right: 16,
    alignItems: "center",
  },
  // CARG 07.38: barra de 44, com 14 nas laterais, 12 em cima e embaixo, e uma
  // sombra suave.
  toast: {
    width: "100%",
    maxWidth: 688,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.grey[900],
    shadowColor: "#000000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.12,
    shadowRadius: 12,
    elevation: 6,
  },
  message: {
    ...typography.body,
    ...fontVariants.inter.medium,
    flex: 1,
    color: colors.text.onBrand,
  },
});
