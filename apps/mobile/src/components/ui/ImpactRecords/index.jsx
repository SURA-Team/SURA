import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Cartão com um registro por item que impediu a operação, nos bloqueios de
 * retirada de Vínculos (VINC 10.03 e 10.06): miniatura lilás com o ícone, nome
 * em destaque e a contagem embaixo, separados por um divisor.
 *
 * @param {Array<{ icon: string, name: string, subtitle?: string }>} records
 * @param {string | null} [more] resumo do que não coube ("E mais 2 propriedades.").
 */
export default function ImpactRecords({ records, more }) {
  if (!records?.length) return null;

  return (
    <View style={styles.card} testID="impact-records">
      {records.map((record, index) => (
        <View
          key={`${record.name}-${index}`}
          style={[styles.record, index > 0 && styles.recordDivider]}
        >
          <View style={styles.thumbnail}>
            <Icon color={colors.palette.primary[600]} name={record.icon} size={20} />
          </View>
          <View style={styles.texts}>
            <Text numberOfLines={1} style={styles.name}>
              {record.name}
            </Text>
            {record.subtitle ? (
              <Text numberOfLines={1} style={styles.subtitle}>
                {record.subtitle}
              </Text>
            ) : null}
          </View>
        </View>
      ))}
      {more ? <Text style={styles.more}>{more}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    alignSelf: "stretch",
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  record: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  recordDivider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  thumbnail: {
    width: 32,
    height: 32,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 4 },
  name: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  more: {
    ...fontVariants.inter.regular,
    paddingVertical: 12,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
  },
  subtitle: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
