import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

export const PAGE_HEADING_APPEARANCES = Object.freeze({
  DEFAULT: "default",
  // Frames de cargo (CARG 07.01, 07.14 e 07.27): "Voltar" de 16 numa linha de
  // 44, título com entrelinha de 32 e subtítulo cinza (SPEC-007, D18).
  FRAME: "frame",
});

/**
 * Topo das telas internas dos wireframes de Estrutura Organizacional: o link
 * "Voltar", o título e o subtítulo opcional (PROP 02.1, 03, 04.1 e 05).
 *
 * Sem `onBack`, o link não aparece.
 *
 * @param {string} [backIconColor] cor da seta do "Voltar"; nos frames de cargo
 *   a seta é azul-marinho como o texto (CARG 07.14 e 07.27).
 * @param {"default" | "frame"} [appearance] `PAGE_HEADING_APPEARANCES`.
 */
export default function PageHeading({
  title,
  subtitle,
  onBack,
  backLabel = "Voltar",
  backAccessibilityLabel,
  backIconColor = colors.brand.primary,
  appearance = PAGE_HEADING_APPEARANCES.DEFAULT,
  style,
}) {
  const isFrame = appearance === PAGE_HEADING_APPEARANCES.FRAME;

  return (
    <View style={[styles.container, style]}>
      {onBack ? (
        <Pressable
          accessibilityLabel={backAccessibilityLabel ?? backLabel}
          accessibilityRole="button"
          hitSlop={{ top: 8, bottom: 8, left: 4, right: 12 }}
          onPress={onBack}
          style={({ pressed }) => [styles.back, isFrame && styles.backFrame, pressed && styles.pressed]}
        >
          <Icon color={backIconColor} name="arrow-left" size={20} />
          <Text style={[styles.backLabel, isFrame && styles.backLabelFrame]}>{backLabel}</Text>
        </Pressable>
      ) : null}
      <Text accessibilityRole="header" style={[styles.title, isFrame && styles.titleFrame]}>
        {title}
      </Text>
      {subtitle ? (
        <Text style={[styles.subtitle, isFrame && styles.subtitleFrame]}>{subtitle}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 4 },
  back: {
    minHeight: 28,
    flexDirection: "row",
    alignItems: "center",
    alignSelf: "flex-start",
    gap: 6,
  },
  // Linha de 44: 13 acima e 8 abaixo do texto (CARG 07.14).
  backFrame: { paddingTop: 13, paddingBottom: 8 },
  backLabel: {
    ...typography.p,
    ...fontVariants.inter.medium,
    color: colors.brand.deep,
  },
  backLabelFrame: { fontSize: 16, lineHeight: 23 },
  title: {
    ...typography.h3,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  titleFrame: { lineHeight: 32 },
  subtitle: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  // Texto de apoio em cinza, para não disputar atenção com o título.
  subtitleFrame: { color: colors.palette.grey[500] },
  pressed: { opacity: 0.7 },
});
