import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

export const CARD_VARIANTS = Object.freeze({
  // Cartões da lista e do detalhe (PROP 01 e 03): borda cinza, radius 16.
  DEFAULT: "default",
  // Cartões da edição e do setor (PROP 04 e 05): borda bege, radius 12.
  WARM: "warm",
  // Cartões dos frames de cargo (CARG 07.27 e 07.17): borda cinza, raio 16, 12
  // entre os itens, título com entrelinha de 23 e descrição cinza de 14
  // (SPEC-007, D18).
  FRAME: "frame",
});

/**
 * Cartão branco com borda, com título e descrição opcionais.
 *
 * @param {"default" | "warm" | "frame"} [variant] `CARD_VARIANTS`.
 * @param {boolean} [elevated] sombra suave, como nos cartões de resumo.
 * @param {React.ReactNode} [headerRight] conteúdo à direita do título, como o
 *   link "Ver mais" do histórico.
 * @param {object} [titleStyle] ajuste do título, como o de 16 dos cartões do
 *   setor na propriedade (PROP 09.03).
 */
export default function Card({
  title,
  titleStyle,
  description,
  descriptionStyle,
  headerRight,
  variant = CARD_VARIANTS.DEFAULT,
  elevated = false,
  children,
  style,
}) {
  const isWarm = variant === CARD_VARIANTS.WARM;
  const isFrame = variant === CARD_VARIANTS.FRAME;
  const hasHeader = Boolean(title || headerRight);

  return (
    <View
      style={[
        styles.card,
        isWarm ? styles.warm : styles.default,
        isFrame && styles.frame,
        elevated && (isWarm ? styles.elevatedWarm : styles.elevated),
        style,
      ]}
    >
      {hasHeader ? (
        <View style={styles.header}>
          <View style={styles.headerTexts}>
            {title ? (
              <Text
                accessibilityRole="header"
                style={[
                  isWarm ? styles.titleWarm : [styles.title, isFrame && styles.titleFrame],
                  titleStyle,
                ]}
              >
                {title}
              </Text>
            ) : null}
            {description ? (
              <Text style={[styles.description, isFrame && styles.descriptionFrame, descriptionStyle]}>
                {description}
              </Text>
            ) : null}
          </View>
          {headerRight}
        </View>
      ) : null}
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 16,
    borderWidth: 1,
    backgroundColor: colors.surface.default,
  },
  default: { borderColor: colors.palette.grey[200], borderRadius: 16 },
  warm: { borderColor: colors.wireframe.cardBorderWarm, borderRadius: 12 },
  frame: { gap: 12 },
  elevated: {
    shadowColor: "#000000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.05,
    shadowRadius: 6,
    elevation: 1,
  },
  elevatedWarm: {
    shadowColor: "#1F1A2E",
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.08,
    shadowRadius: 16,
    elevation: 2,
  },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  headerTexts: { flex: 1, gap: 4 },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  titleWarm: {
    ...typography.h5,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.heading,
  },
  description: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  titleFrame: { lineHeight: 23 },
  descriptionFrame: { ...typography.p, color: colors.palette.grey[500] },
});
