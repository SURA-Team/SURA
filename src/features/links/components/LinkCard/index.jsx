import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Cartão das telas de Vínculos (VINC 02, 03.1, 04.1, 05.1 e 06.1): nome, linhas
 * de apoio e selos. Tocar em qualquer parte abre a tela seguinte.
 *
 * @param {string[]} [lines] textos de apoio, um por linha.
 * @param {{ label: string, background?: string, color?: string, accessibilityLabel?: string }[]} [badges]
 */
export default function LinkCard({ title, lines = [], badges = [], onPress }) {
  return (
    <Pressable
      accessibilityHint="Abre a seleção"
      accessibilityLabel={[title, ...lines, ...badges.map((badge) => badge.label)].join(", ")}
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
    >
      <View style={styles.texts}>
        <Text numberOfLines={2} style={styles.title}>
          {title}
        </Text>
        {lines.filter(Boolean).map((line) => (
          <Text key={line} numberOfLines={2} style={styles.line}>
            {line}
          </Text>
        ))}
        {badges.length > 0 ? (
          <View style={styles.badges}>
            {badges.map((badge) => (
              <StatusBadge
                accessibilityLabel={badge.accessibilityLabel ?? badge.label}
                background={badge.background}
                color={badge.color}
                key={badge.label}
                label={badge.label}
              />
            ))}
          </View>
        ) : null}
      </View>
      <Icon color={colors.palette.grey[600]} name="chevron-right" size={16} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    padding: 15,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 17,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  pressed: { opacity: 0.75 },
  texts: { flex: 1, gap: 6 },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.primary,
  },
  line: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  badges: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
});
