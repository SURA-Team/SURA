import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Conteúdo entre o texto e os botões dos pop-ups da inativação de setor:
 * a caixa de efeitos do SET 06.42 (`effects`) ou "Vinculado a" com os tipos
 * do SET 06.44 (`blockingTypes`), mais o complemento dos convites (`note`).
 * O app não tem o ícone "list" do frame; fica o mais próximo ("menu").
 */
export default function SectorInactivationContent({ effects, blockingTypes, note }) {
  if (effects?.length) {
    return (
      <View style={styles.effects} testID="sector-inactivation-effects">
        {effects.map((effect) => (
          <View key={effect.text} style={styles.effectRow}>
            <Icon color={colors.palette.grey[600]} name={effect.icon} size={16} />
            <Text style={styles.effectText}>{effect.text}</Text>
          </View>
        ))}
      </View>
    );
  }

  if (!blockingTypes?.length && !note) return null;

  return (
    <View style={styles.blocking}>
      {blockingTypes?.length ? (
        <>
          <Text style={styles.label}>VINCULADO A</Text>
          <View style={styles.chips}>
            {blockingTypes.map((type) => (
              <View key={type} style={styles.chip}>
                <Text style={styles.chipText}>{type}</Text>
              </View>
            ))}
          </View>
        </>
      ) : null}
      {note ? <Text style={styles.effectText}>{note}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  // SET 06.42: caixa branca com borda, 12 de raio, 12 × 14 de respiro.
  effects: {
    gap: 8,
    paddingVertical: 12,
    paddingHorizontal: 14,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  effectRow: { flexDirection: "row", alignItems: "flex-start", gap: 8 },
  effectText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  blocking: { gap: 8 },
  label: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  chipText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.primary[600],
  },
});
