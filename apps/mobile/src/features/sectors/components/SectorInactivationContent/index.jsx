import { StyleSheet, Text, View } from "react-native";
import ImpactSections from "@/components/ui/ImpactSections";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Conteúdo entre o texto e os botões dos pop-ups da inativação de setor: as
 * caixas de efeitos da confirmação (`sections`, SET 10.01 e 10.02) ou "O que
 * impede" com um registro por tipo de propriedade (`blockingTypes`, SET 10.03).
 */
export default function SectorInactivationContent({ sections, blockingTypes }) {
  if (sections?.length) return <ImpactSections sections={sections} />;

  if (!blockingTypes?.length) return null;

  return (
    <View style={styles.blocking} testID="sector-inactivation-block-types">
      <Text style={styles.label}>O QUE IMPEDE</Text>
      <View style={styles.card}>
        {blockingTypes.map((type, index) => (
          <View key={type} style={[styles.record, index > 0 && styles.recordDivider]}>
            <View style={styles.thumbnail}>
              <Icon color={colors.palette.primary[600]} name="buildings-phosphor" size={20} />
            </View>
            <Text style={styles.recordName}>{type}</Text>
            <Icon color={colors.palette.grey[400]} name="caret-right-phosphor" size={16} />
          </View>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  blocking: { alignSelf: "stretch", gap: 8 },
  label: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[600],
  },
  card: {
    paddingHorizontal: 14,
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
  recordName: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
});
