import { StyleSheet, Text, View } from "react-native";
import {
  UNAVAILABLE_VALUE,
  formatCountValue,
} from "@/features/job-titles/job-title-counts";
import { colors, fontVariants } from "@/theme";

/**
 * Caixas de número da lista e do detalhe do cargo (CARG 11.01 a 11.04), duas
 * por linha. A caixa sem valor (`undefined`, fora do alcance) não aparece.
 */
export default function JobTitleNumbers({ numbers }) {
  return (
    <View style={styles.numbers}>
      {numbers
        .filter(({ value }) => value !== undefined)
        .map(({ label, value }) => {
          const text = formatCountValue(value);

          return (
            <View
              accessible
              accessibilityLabel={`${label}: ${value === null ? "indisponível" : text}`}
              key={label}
              style={styles.tile}
            >
              <Text style={[styles.value, text === UNAVAILABLE_VALUE && styles.unavailable]}>
                {text}
              </Text>
              <Text style={styles.label}>{label}</Text>
            </View>
          );
        })}
    </View>
  );
}

const styles = StyleSheet.create({
  numbers: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  // Metade da linha, contando o espaço entre as caixas.
  tile: {
    flexGrow: 1,
    flexBasis: "45%",
    alignItems: "center",
    gap: 2,
    paddingHorizontal: 2,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  value: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.brand.deep,
  },
  unavailable: { color: colors.palette.grey[500] },
  label: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
});
