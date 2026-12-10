import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import { getJobTitleStatusPresentation } from "@/features/job-titles/job-title-presentation";
import { JOB_TITLE_STATUS } from "@/services/job-titles/job-titles-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Item do catálogo de cargos (CARG 07.01): ícone de pessoa, nome, situação e
 * seta na mesma linha; o nome do cargo inativo fica em cinza. Tocar no item
 * abre o detalhe. O cargo do catálogo não tem setor (RN-ORG-201), e a contagem
 * de colaboradores fica para a SPEC-011 (SPEC-007, FR-002 e FR-004). O código
 * interno não aparece (RN-ORG-88).
 *
 * O frame agrupa os itens num cartão só, com divisórias; a spec (história 1)
 * fala em "um card por cargo". Enquanto a UX/UI não decide, cada cargo segue
 * no seu cartão.
 */
export default function JobTitleCard({ jobTitle, onPress }) {
  const status = getJobTitleStatusPresentation(jobTitle.status);
  const isInactive = jobTitle.status !== JOB_TITLE_STATUS.ACTIVE;

  return (
    <Pressable
      accessibilityHint="Abre os detalhes do cargo"
      accessibilityLabel={`${jobTitle.name}, ${status.label}`}
      accessibilityRole="button"
      onPress={() => onPress?.(jobTitle)}
      style={({ pressed }) => [styles.card, pressed && styles.cardPressed]}
    >
      <View style={styles.iconBox}>
        <Icon color={colors.brand.primary} name="user" size={20} />
      </View>
      <Text numberOfLines={2} style={[styles.name, isInactive && styles.nameInactive]}>
        {jobTitle.name}
      </Text>
      <StatusBadge background={status.background} color={status.color} label={status.label} />
      <Icon color={colors.palette.grey[500]} name="chevron-right" size={18} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  cardPressed: { opacity: 0.85 },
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
    ...fontVariants.inter.semiBold,
    flex: 1,
    color: colors.text.primary,
  },
  nameInactive: { color: colors.palette.grey[500] },
});
