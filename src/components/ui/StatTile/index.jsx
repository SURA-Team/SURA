import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

export const STAT_TILE_VARIANTS = Object.freeze({
  // Número em destaque sobre o rótulo: um resumo que merece atenção, como os
  // totais dos detalhes de uma propriedade.
  HIGHLIGHT: "highlight",
  // Rótulo sobre o valor, em tamanho de texto: vários dados lado a lado dentro
  // de um cartão de listagem.
  COMPACT: "compact",
});

/**
 * Caixa com um dado e o seu rótulo.
 *
 * Não define largura: quem usa decide se as caixas dividem a linha (`flex: 1`)
 * ou quebram em grade.
 *
 * @param {string} label o que o valor mede.
 * @param {string|number} value o dado.
 * @param {"highlight" | "compact"} [variant] ver `STAT_TILE_VARIANTS`.
 */
export default function StatTile({
  label,
  value,
  variant = STAT_TILE_VARIANTS.HIGHLIGHT,
  style,
}) {
  const isCompact = variant === STAT_TILE_VARIANTS.COMPACT;

  return (
    <View
      accessible
      accessibilityLabel={`${label}: ${value}`}
      style={[styles.tile, isCompact && styles.tileCompact, style]}
    >
      {isCompact ? (
        <>
          <Text numberOfLines={1} style={styles.compactLabel}>
            {label}
          </Text>
          {/* Sem limite de linhas: numa coluna estreita, um valor como "Hotéis
              e sedes" quebra em vez de sumir nas reticências. */}
          <Text style={styles.compactValue}>{value}</Text>
        </>
      ) : (
        <>
          <Text numberOfLines={1} style={styles.value}>
            {value}
          </Text>
          <Text style={styles.label}>{label}</Text>
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  tile: {
    padding: 12,
    gap: 5,
    borderWidth: 1,
    borderColor: colors.border.lavenderStrong,
    borderRadius: 12,
    backgroundColor: colors.surface.tintStrong,
  },
  tileCompact: {
    paddingHorizontal: 8,
    paddingVertical: 6,
    gap: 2,
    borderColor: colors.border.lavender,
    borderRadius: 8,
  },
  value: {
    ...typography.h4,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  label: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  compactLabel: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  compactValue: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
});
