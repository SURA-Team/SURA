import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Resumo lilás do registro em edição, com o ícone numa miniatura branca, o nome
 * e uma linha de apoio (PROP 05.29 e SET 06.49).
 *
 * @param {string} icon nome do `Icon` da miniatura.
 * @param {string} title nome do registro.
 * @param {string} [caption] linha de apoio, como "Sede • Curitiba, Paraná • Ativa".
 */
export default function SummaryCard({ icon, title, caption }) {
  return (
    <View style={styles.card}>
      <View style={styles.thumbnail}>
        <Icon color={colors.brand.primary} name={icon} size={20} />
      </View>
      <View style={styles.texts}>
        <Text style={styles.title}>{title}</Text>
        {caption ? <Text style={styles.caption}>{caption}</Text> : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    paddingVertical: 12,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  thumbnail: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.surface.default,
  },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.brand.deep,
  },
  caption: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
});
