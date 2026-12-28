import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import { formatLinkedCount } from "@/features/job-titles/job-title-counts";
import { getJobTitleStatusPresentation } from "@/features/job-titles/job-title-presentation";
import { jobTitleTagStyles } from "@/features/job-titles/job-title-tag-styles";
import { JOB_TITLE_STATUS } from "@/services/job-titles/job-titles-service";
import { colors, fontVariants } from "@/theme";

/**
 * Linha do catálogo de cargos (CARG 07.01 e 11.01): ícone de pessoa, nome com a
 * situação, "N vinculados" embaixo e seta; o nome do cargo inativo fica em
 * cinza. Tocar na linha abre o detalhe. O cargo do catálogo não tem setor
 * (RN-ORG-201). O código interno não aparece (RN-ORG-88).
 *
 * As linhas ficam num cartão único, com divisórias, como no frame (resposta da
 * UX/UI de 2026-12-10): o cartão e as divisórias são da lista.
 */
export default function JobTitleCard({ jobTitle, onPress }) {
  const status = getJobTitleStatusPresentation(jobTitle.status);
  const isInactive = jobTitle.status !== JOB_TITLE_STATUS.ACTIVE;
  const linked = formatLinkedCount(jobTitle.collaboratorsCount);

  return (
    <Pressable
      accessibilityHint="Abre os detalhes do cargo"
      accessibilityLabel={[jobTitle.name, status.label, linked].filter(Boolean).join(", ")}
      accessibilityRole="button"
      onPress={() => onPress?.(jobTitle)}
      style={({ pressed }) => [styles.row, pressed && styles.rowPressed]}
    >
      <View style={styles.iconBox}>
        <Icon color={colors.brand.primary} name="user" size={20} />
      </View>
      <View style={styles.texts}>
        <View style={styles.titleLine}>
          <Text numberOfLines={2} style={[styles.name, isInactive && styles.nameInactive]}>
            {jobTitle.name}
          </Text>
          <StatusBadge
            background={status.background}
            color={status.color}
            label={status.label}
            style={jobTitleTagStyles.badge}
            textStyle={jobTitleTagStyles.badgeText}
          />
        </View>
        {linked ? <Text style={styles.linked}>{linked}</Text> : null}
      </View>
      <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  // Linha de 64 com o ícone de 40, como no frame (CARG 07.01).
  row: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingVertical: 12,
  },
  rowPressed: { opacity: 0.7 },
  iconBox: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, minWidth: 0, gap: 4 },
  titleLine: { flexDirection: "row", alignItems: "center", gap: 6 },
  linked: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  // CARG 07.01: Inter SemiBold 16, como o nome nas linhas do frame.
  name: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    flex: 1,
    color: colors.palette.grey[900],
  },
  nameInactive: { color: colors.palette.grey[500] },
});
