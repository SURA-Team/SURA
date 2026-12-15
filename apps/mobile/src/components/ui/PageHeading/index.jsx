import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Topo das telas internas dos wireframes de Estrutura Organizacional: o link
 * "Voltar", o título e o subtítulo opcional (PROP 02.1, 03, 04.1 e 05).
 *
 * Sem `onBack`, o link não aparece.
 *
 * @param {"default" | "frame"} [variant] `frame` segue o "Cabeçalho da página"
 *   das páginas SPEC 009 e SPEC 013 do Figma: "Voltar" em 16 numa área de 44,
 *   seta e texto em roxo escuro, título com altura de linha 32 e subtítulo
 *   cinza 500.
 */
export default function PageHeading({
  title,
  subtitle,
  onBack,
  backLabel = "Voltar",
  backAccessibilityLabel,
  variant = "default",
  style,
}) {
  const isFrame = variant === "frame";

  return (
    <View style={[styles.container, style]}>
      {onBack ? (
        <Pressable
          accessibilityLabel={backAccessibilityLabel ?? backLabel}
          accessibilityRole="button"
          hitSlop={{ top: 8, bottom: 8, left: 4, right: 12 }}
          onPress={onBack}
          style={({ pressed }) => [styles.back, isFrame && frameStyles.back, pressed && styles.pressed]}
        >
          <Icon color={isFrame ? colors.brand.deep : colors.brand.primary} name="arrow-left" size={20} />
          <Text style={[styles.backLabel, isFrame && frameStyles.backLabel]}>{backLabel}</Text>
        </Pressable>
      ) : null}
      <Text accessibilityRole="header" style={[styles.title, isFrame && frameStyles.title]}>
        {title}
      </Text>
      {subtitle ? <Text style={[styles.subtitle, isFrame && frameStyles.subtitle]}>{subtitle}</Text> : null}
    </View>
  );
}

// Valores do PROP 09.03 e do PROP 09.14 (frame "Cabeçalho da página").
const frameStyles = StyleSheet.create({
  back: { minHeight: 44, paddingTop: 13, paddingBottom: 8 },
  backLabel: { fontSize: 16, lineHeight: 23 },
  title: { lineHeight: 32 },
  subtitle: { color: colors.palette.grey[500] },
});

const styles = StyleSheet.create({
  container: { gap: 4 },
  back: {
    minHeight: 28,
    flexDirection: "row",
    alignItems: "center",
    alignSelf: "flex-start",
    gap: 6,
  },
  backLabel: {
    ...typography.p,
    ...fontVariants.inter.medium,
    color: colors.brand.deep,
  },
  title: {
    ...typography.h3,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  subtitle: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  pressed: { opacity: 0.7 },
});
