import { StyleSheet, Text, TouchableOpacity } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Seta com "Voltar" que leva ao nível anterior.
 *
 * Só cuida da aparência: o espaçamento em volta fica com quem usa, já que cada
 * tela o encaixa numa margem diferente.
 *
 * @param {"default" | "frame" | "entry"} [variant] `frame` segue o "Voltar" dos
 *   frames de Arquivos (ARQ 01.23 a 01.31): seta e texto em roxo escuro, Inter
 *   16. `entry` segue o da entrada e do primeiro acesso (AUTH 02 e USR 17.08).
 * @param {number} [iconSize] tamanho da seta.
 * @param {string} [color] cor da seta e do texto, para o frame que a desenha diferente
 *   da aparência escolhida, como o das notificações (NOTIF 40.03).
 */
export default function BackButton({
  onPress,
  label = "Voltar",
  accessibilityLabel,
  variant = "default",
  iconSize = 20,
  color,
  style,
}) {
  const isFrame = variant === "frame";

  return (
    <TouchableOpacity
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? label}
      activeOpacity={0.7}
      onPress={onPress}
      style={[styles.button, style]}
    >
      <Icon
        name="arrow-left"
        size={iconSize}
        color={color ?? (isFrame ? colors.brand.deep : colors.brand.primary)}
      />
      <Text
        style={[
          styles.label,
          isFrame && styles.frameLabel,
          variant === "entry" && styles.entryLabel,
          color && { color },
        ]}
      >
        {label}
      </Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  button: {
    flexDirection: "row",
    alignItems: "center",
    alignSelf: "flex-start",
    gap: 8,
    minHeight: 48,
  },
  label: {
    ...typography.p,
    ...fontVariants.montserrat.medium,
    color: colors.brand.primary,
  },
  frameLabel: {
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 23,
    color: colors.brand.deep,
  },
  entryLabel: { ...fontVariants.inter.semiBold },
});
