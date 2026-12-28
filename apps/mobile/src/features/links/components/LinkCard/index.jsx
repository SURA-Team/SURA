import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import { colors, fontVariants, shadows, typography } from "@/theme";

export const LINK_CARD_VARIANTS = Object.freeze({
  // Menu Vínculos e Perfis.
  DEFAULT: "default",
  // Cartão do tipo de propriedade (VINC 11.01): `meta` sob o nome, os selos à
  // esquerda, embaixo, e sem sombra.
  PROPERTY_TYPE: "property-type",
  // Linha das listas de Setores e de Cargos (VINC 08.23 e 08.44), dentro da
  // `LinkList`: o primeiro selo ao lado do nome e `meta` embaixo.
  ROW: "row",
});

/**
 * Cartão das telas de Vínculos (VINC 02, 06.1, 08.23, 08.44 e 11.01): nome, linhas
 * de apoio e selos. Tocar em qualquer parte abre a tela seguinte.
 *
 * Com `icon`, é o cartão do menu Vínculos (VINC 02): o ícone num quadrado à
 * esquerda do nome, a seta no alto e o rodapé com `meta` à esquerda e os selos,
 * compactos, à direita. Sem ele, é o cartão de Perfis. As listas de tipos, de
 * setores e de cargos têm variantes próprias.
 *
 * @param {string[]} [lines] textos de apoio, um por linha.
 * @param {number} [lineLimit] na variante `ROW`, até quantas linhas cada texto de apoio
 *   ocupa antes de ser cortado.
 * @param {{ label: string, background?: string, color?: string, icon?: string, accessibilityLabel?: string }[]} [badges]
 * @param {string} [icon] nome do `Icon` do tipo de vínculo.
 * @param {string} [meta] texto ao lado dos selos, como "2 tipos".
 * @param {"default" | "property-type" | "row"} [variant] `LINK_CARD_VARIANTS`; as
 *   duas últimas pedem `icon`.
 */
export default function LinkCard({
  title,
  lines = [],
  lineLimit = 1,
  badges = [],
  icon,
  meta,
  onPress,
  variant = LINK_CARD_VARIANTS.DEFAULT,
}) {
  const isPropertyType = variant === LINK_CARD_VARIANTS.PROPERTY_TYPE;
  const isRow = variant === LINK_CARD_VARIANTS.ROW;
  const isListCard = isPropertyType || isRow;
  const cardStyle = isRow
    ? styles.row
    : isPropertyType
      ? styles.propertyTypeCard
      : icon
        ? styles.typeCard
        : styles.card;
  const shownLines = lines.filter(Boolean);
  const badgeList = badges.map((badge) => (
    <StatusBadge
      accessibilityLabel={badge.accessibilityLabel ?? badge.label}
      background={badge.background}
      color={badge.color}
      icon={badge.icon}
      iconSize={isListCard ? 16 : undefined}
      key={badge.label}
      label={badge.label}
      style={isListCard ? styles.listBadge : icon ? styles.typeBadge : undefined}
      textStyle={isListCard ? styles.listBadgeText : icon ? styles.typeBadgeText : undefined}
    />
  ));

  function renderPropertyType() {
    return (
      <>
        <View style={styles.propertyTypeHeader}>
          <ListIcon name={icon} />
          <View style={styles.propertyTypeTexts}>
            <Text numberOfLines={2} style={styles.listTitle}>
              {title}
            </Text>
            {meta ? <Text style={styles.listLine}>{meta}</Text> : null}
          </View>
          <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
        </View>
        <View style={styles.listBadges}>{badgeList}</View>
      </>
    );
  }

  function renderRow() {
    const [statusBadge, ...otherBadges] = badgeList;

    return (
      <>
        <ListIcon name={icon} />
        <View style={styles.rowTexts}>
          <View style={styles.rowHeading}>
            <Text numberOfLines={2} style={[styles.listTitle, styles.rowTitle]}>
              {title}
            </Text>
            {statusBadge}
          </View>
          {shownLines.map((line) => (
            <Text key={line} numberOfLines={lineLimit} style={styles.listLine}>
              {line}
            </Text>
          ))}
          {meta ? <Text style={styles.listLine}>{meta}</Text> : null}
          {otherBadges.length > 0 ? <View style={styles.listBadges}>{otherBadges}</View> : null}
        </View>
        <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
      </>
    );
  }

  return (
    <Pressable
      accessibilityHint="Abre a seleção"
      accessibilityLabel={[title, ...shownLines, ...badges.map((badge) => badge.label), meta]
        .filter(Boolean)
        .join(", ")}
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [cardStyle, pressed && styles.pressed]}
    >
      {isPropertyType ? (
        renderPropertyType()
      ) : isRow ? (
        renderRow()
      ) : icon ? (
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
              {meta ? <Text style={styles.typeMeta}>{meta}</Text> : <View />}
              {badges.length > 0 ? <View style={styles.typeBadges}>{badgeList}</View> : null}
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

/** Ícone de 20 no quadrado lilás das listas (VINC 08.23, 08.44 e 11.01). */
function ListIcon({ name }) {
  return (
    <View style={styles.listIconTile}>
      <Icon color={colors.brand.primary} name={name} size={20} />
    </View>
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
  // Cartão do menu Vínculos (VINC 02): borda grey 200, raio 16, 16
  // de respiro e 16 entre o cabeçalho e o rodapé.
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
    color: colors.palette.grey[900],
  },
  typeLine: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  typeChevron: { paddingTop: 4 },
  // "24 setores" à esquerda e o selo à direita, na mesma linha.
  typeFooter: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  typeMeta: {
    flexShrink: 1,
    fontSize: 12,
    lineHeight: 16,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  typeBadges: { flexDirection: "row", flexWrap: "wrap", justifyContent: "flex-end", gap: 6 },
  // Selo compacto do frame: 11 px, seminegrito, 4 × 10 de respiro.
  typeBadge: { minHeight: 21, paddingVertical: 4, paddingHorizontal: 10, borderRadius: 12 },
  typeBadgeText: { fontSize: 11, lineHeight: 13 },
  // Tipo de propriedade (VINC 11.01).
  propertyTypeCard: {
    gap: 10,
    padding: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  propertyTypeHeader: { flexDirection: "row", alignItems: "center", gap: 12 },
  propertyTypeTexts: { flex: 1, minWidth: 0, gap: 2 },
  // Linha das listas de Setores e de Cargos (VINC 08.23 e 08.44).
  // O respiro lateral é da linha: o toque vale até as bordas do cartão.
  row: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  rowTexts: { flex: 1, minWidth: 0, gap: 4 },
  rowHeading: { flexDirection: "row", alignItems: "center", gap: 6 },
  rowTitle: { flex: 1 },
  // Comuns às duas.
  listIconTile: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  listTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  listLine: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  listBadges: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  listBadge: { minHeight: 20, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  listBadgeText: { fontSize: 11, lineHeight: 16 },
});
