import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Cartão das telas de Vínculos (VINC 02, 03.1, 04.1, 05.1 e 06.1): nome, linhas
 * de apoio e selos. Tocar em qualquer parte abre a tela seguinte.
 *
 * Com `icon`, é o cartão do tipo de vínculo revisado (VINC 02 da página REVIEW
 * TELAS; TASK-ORG-045): o ícone num quadrado à esquerda do nome, a seta no alto
 * e os selos na mesma linha de `meta`. Sem ele, o cartão das listas não muda.
 *
 * @param {string[]} [lines] textos de apoio, um por linha.
 * @param {{ label: string, background?: string, color?: string, icon?: string, accessibilityLabel?: string }[]} [badges]
 * @param {string} [icon] nome do `Icon` do tipo de vínculo.
 * @param {string} [meta] texto ao lado dos selos, como "2 tipos".
 */
export default function LinkCard({ title, lines = [], badges = [], icon, meta, onPress }) {
  const shownLines = lines.filter(Boolean);
  const badgeList = badges.map((badge) => (
    <StatusBadge
      accessibilityLabel={badge.accessibilityLabel ?? badge.label}
      background={badge.background}
      color={badge.color}
      icon={badge.icon}
      key={badge.label}
      label={badge.label}
    />
  ));

  return (
    <Pressable
      accessibilityHint="Abre a seleção"
      accessibilityLabel={[title, ...shownLines, ...badges.map((badge) => badge.label), meta]
        .filter(Boolean)
        .join(", ")}
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [icon ? styles.typeCard : styles.card, pressed && styles.pressed]}
    >
      {icon ? (
        <>
          <View style={styles.typeHeader}>
            <View style={styles.iconTile}>
              <Icon color={colors.brand.primary} name={icon} size={20} />
            </View>
            <View style={styles.typeTexts}>
              <Text numberOfLines={2} style={styles.typeTitle}>
                {title}
              </Text>
              {shownLines.map((line) => (
                <Text key={line} numberOfLines={2} style={styles.typeLine}>
                  {line}
                </Text>
              ))}
            </View>
            <View style={styles.typeChevron}>
              <Icon color={colors.palette.grey[600]} name="chevron-right" size={20} />
            </View>
          </View>
          {badges.length > 0 || meta ? (
            <View style={styles.typeFooter}>
              {badgeList}
              {meta ? <Text style={styles.typeMeta}>{meta}</Text> : null}
            </View>
          ) : null}
        </>
      ) : (
        <>
          <View style={styles.texts}>
            <Text numberOfLines={2} style={styles.title}>
              {title}
            </Text>
            {shownLines.map((line) => (
              <Text key={line} numberOfLines={2} style={styles.line}>
                {line}
              </Text>
            ))}
            {badges.length > 0 ? <View style={styles.badges}>{badgeList}</View> : null}
          </View>
          <Icon color={colors.palette.grey[600]} name="chevron-right" size={16} />
        </>
      )}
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
  // VINC 02 revisado: borda grey 200, raio 16, 16 de respiro e 16 entre as linhas.
  typeCard: {
    gap: 16,
    padding: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  typeHeader: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  iconTile: {
    width: 40,
    height: 40,
    borderRadius: 8.8,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.surface.tint,
  },
  typeTexts: { flex: 1, gap: 2 },
  typeTitle: {
    fontSize: 16,
    lineHeight: 24,
    ...fontVariants.inter.bold,
    color: colors.text.primary,
  },
  typeLine: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  typeChevron: { paddingTop: 4 },
  typeFooter: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 12 },
  typeMeta: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
});
