import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import StatusBadge from "@/components/ui/StatusBadge";
import { getJobTitleStatusPresentation } from "@/features/job-titles/job-title-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Card do catálogo de cargos (CARG 01). O frame mostra o setor e os
 * colaboradores do cargo: o cargo do catálogo não tem setor (RN-ORG-201), e a
 * contagem de colaboradores fica para a SPEC-011 (SPEC-007, D7). O código
 * interno não aparece (RN-ORG-88).
 */
export default function JobTitleCard({ jobTitle, onPress }) {
  const status = getJobTitleStatusPresentation(jobTitle.status);

  return (
    <View style={styles.card}>
      <View style={styles.headerRow}>
        <Text numberOfLines={2} style={styles.name}>
          {jobTitle.name}
        </Text>
        <StatusBadge background={status.background} color={status.color} label={status.label} />
      </View>

      {jobTitle.description ? (
        <Text numberOfLines={2} style={styles.description}>
          {jobTitle.description}
        </Text>
      ) : null}

      {onPress ? (
        <Button
          accessibilityLabel={`Ver detalhes de ${jobTitle.name}`}
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label="Ver detalhes"
          onPress={() => onPress(jobTitle)}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.detailsButton}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 15,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 17,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  headerRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 10,
  },
  name: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    flex: 1,
    color: colors.text.primary,
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  detailsButton: { borderRadius: 12 },
});
