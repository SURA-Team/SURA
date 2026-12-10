import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Topo das telas internas dos wireframes de Estrutura Organizacional: o link
 * "Voltar", o título e o subtítulo opcional (PROP 02.1, 03, 04.1 e 05).
 *
 * Sem `onBack`, o link não aparece.
 *
 * @param {string} [backIconColor] cor da seta do "Voltar"; nos frames de cargo
 *   a seta é azul-marinho como o texto (CARG 07.14 e 07.27).
 */
export default function PageHeading({
  title,
  subtitle,
  onBack,
  backLabel = "Voltar",
  backAccessibilityLabel,
  backIconColor = colors.brand.primary,
  style,
}) {
  return (
    <View style={[styles.container, style]}>
      {onBack ? (
        <Pressable
          accessibilityLabel={backAccessibilityLabel ?? backLabel}
          accessibilityRole="button"
          hitSlop={{ top: 8, bottom: 8, left: 4, right: 12 }}
          onPress={onBack}
          style={({ pressed }) => [styles.back, pressed && styles.pressed]}
        >
          <Icon color={backIconColor} name="arrow-left" size={20} />
          <Text style={styles.backLabel}>{backLabel}</Text>
        </Pressable>
      ) : null}
      <Text accessibilityRole="header" style={styles.title}>
        {title}
      </Text>
      {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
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
