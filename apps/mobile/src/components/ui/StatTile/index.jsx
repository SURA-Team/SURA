import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants, typography } from "@/theme";

export const STAT_TILE_VARIANTS = Object.freeze({
  // Número grande sobre o rótulo.
  HIGHLIGHT: "highlight",
  // Rótulo sobre o valor, para várias caixas lado a lado num cartão (SET 06.01).
  COMPACT: "compact",
});

/** Caixa com um dado e seu rótulo. A largura fica com quem usa. */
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
          {/* Sem limite de linhas: valor longo quebra em vez de cortar. */}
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
    paddingHorizontal: 10,
    paddingVertical: 8,
    gap: 2,
    borderWidth: 0,
    borderRadius: 10,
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
    ...fontVariants.inter.medium,
    fontSize: 11,
    lineHeight: 16,
    color: colors.palette.grey[600],
  },
  compactValue: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.deep,
  },
});
