import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import { getJobTitleStatusPresentation } from "@/features/job-titles/job-title-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Card do catálogo de cargos (CARG 01): ícone, nome e seta, com a situação
 * embaixo, à direita. Tocar no card abre o detalhe. O frame mostra o setor e
 * os colaboradores do cargo: o cargo do catálogo não tem setor (RN-ORG-201), e
 * a contagem de colaboradores fica para a SPEC-011 (SPEC-007, FR-002 e
 * FR-004). O código interno não aparece (RN-ORG-88).
 */
export default function JobTitleCard({ jobTitle, onPress }) {
  const status = getJobTitleStatusPresentation(jobTitle.status);

  return (
    <Pressable
      accessibilityHint="Abre os detalhes do cargo"
      accessibilityLabel={`${jobTitle.name}, ${status.label}`}
      accessibilityRole="button"
      onPress={() => onPress?.(jobTitle)}
      style={({ pressed }) => [styles.card, pressed && styles.cardPressed]}
    >
      <View style={styles.header}>
        <View style={styles.iconBox}>
          <Icon color={colors.brand.primary} name="briefcase" size={20} />
        </View>
        <Text numberOfLines={2} style={styles.name}>
          {jobTitle.name}
        </Text>
        <Icon color={colors.palette.grey[700]} name="chevron-right" size={20} />
      </View>
      <View style={styles.footer}>
        <StatusBadge background={status.background} color={status.color} label={status.label} />
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  cardPressed: { opacity: 0.85 },
  header: { flexDirection: "row", alignItems: "center", gap: 12 },
  iconBox: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  name: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    flex: 1,
    color: colors.text.primary,
  },
  footer: { flexDirection: "row", justifyContent: "flex-end" },
});
