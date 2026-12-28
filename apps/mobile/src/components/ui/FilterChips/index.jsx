import { Pressable, StyleSheet, Text, View } from "react-native";
import Chip from "@/components/ui/Chip";
import { colors, fontVariants } from "@/theme";

// `LIGHT` (padrão): chips lavanda com "Limpar filtros" logo depois. `FILLED`:
// chips roxos com o "x" branco e "Limpar filtros" à direita da linha, como nos
// frames de cargo (CARG 07.05).
export const FILTER_CHIPS_APPEARANCES = Object.freeze({
  LIGHT: "light",
  FILLED: "filled",
});

/**
 * Filtros aplicados a uma lista, cada um com o "x" para retirá-lo, e o link
 * "Limpar filtros" (PROP 01.8, SET 01.8 e CARG 01.8).
 *
 * @param {{ key: string, label: string }[]} chips filtros aplicados.
 * @param {(key: string) => void} onRemove retira um filtro.
 * @param {() => void} onClear retira todos.
 */
export default function FilterChips({
  chips = [],
  onRemove,
  onClear,
  clearLabel = "Limpar filtros",
  appearance = FILTER_CHIPS_APPEARANCES.LIGHT,
  style,
}) {
  if (chips.length === 0) return null;

  if (appearance === FILTER_CHIPS_APPEARANCES.FILLED) {
    return (
      <View style={[styles.filledRow, style]}>
        <View style={styles.container}>
          {chips.map((chip) => (
            <Chip
              key={chip.key}
              label={chip.label}
              onRemove={() => onRemove(chip.key)}
              removeIconColor={colors.text.onBrand}
              removeIconName="x"
              removeIconSize={16}
              removeLabel={`Remover o filtro ${chip.label}`}
              style={styles.filledChip}
              textStyle={styles.filledChipText}
            />
          ))}
        </View>
        <Pressable accessibilityRole="button" hitSlop={8} onPress={onClear}>
          <Text style={[styles.clear, styles.clearFilled]}>{clearLabel}</Text>
        </Pressable>
      </View>
    );
  }

  return (
    <View style={[styles.container, style]}>
      {chips.map((chip) => (
        <Chip
          key={chip.key}
          label={chip.label}
          onRemove={() => onRemove(chip.key)}
          removeLabel={`Remover o filtro ${chip.label}`}
        />
      ))}
      <Pressable accessibilityRole="button" hitSlop={8} onPress={onClear}>
        <Text style={styles.clear}>{clearLabel}</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
    gap: 8,
  },
  clear: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 16,
    color: colors.brand.primary,
  },
  filledRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  // Pílula roxa de 41, sem borda: 11 em cima e embaixo, 12 nas laterais e o
  // "x" de 16 a 6 do texto (CARG 07.05).
  filledChip: {
    paddingTop: 11,
    paddingBottom: 11,
    paddingLeft: 12,
    paddingRight: 12,
    gap: 6,
    borderWidth: 0,
    backgroundColor: colors.brand.primary,
  },
  filledChipText: { ...fontVariants.inter.medium, fontSize: 13, lineHeight: 19, color: colors.text.onBrand },
  clearFilled: { fontSize: 14, lineHeight: 20 },
});
