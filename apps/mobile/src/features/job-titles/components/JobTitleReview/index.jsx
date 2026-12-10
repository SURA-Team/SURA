import { StyleSheet, Text, View } from "react-native";
import Card from "@/components/ui/Card";
import Chip from "@/components/ui/Chip";
import { jobTitleTagStyles } from "@/features/job-titles/job-title-tag-styles";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Etapa "Revisão" do cadastro de cargo (CARG 07.17): um card só, "Revise antes
 * de cadastrar", com o nome e os perfis num bloco e a situação "Ativo" e a
 * descrição noutro, em linhas de rótulo e valor. O cargo não tem setor
 * (RN-ORG-201).
 *
 * @param {{ name: string, roleNames: string[], description: string }} props
 */
export default function JobTitleReview({ name, roleNames, description }) {
  const trimmedDescription = description?.trim();

  return (
    <Card
      description="Confira os dados. Você ainda pode voltar e corrigir."
      title="Revise antes de cadastrar"
    >
      <View style={styles.content}>
        <View style={styles.block}>
          <Text accessibilityRole="header" style={styles.name}>
            {name}
          </Text>
          {roleNames.length > 0 ? (
            <View
              accessibilityLabel={`${roleNames.length === 1 ? "Perfil" : "Perfis"}: ${roleNames.join(", ")}`}
              accessible
              style={styles.chips}
            >
              {roleNames.map((roleName) => (
                <Chip
                  key={roleName}
                  label={roleName}
                  style={jobTitleTagStyles.roleChipSmall}
                  textStyle={jobTitleTagStyles.roleChipSmallText}
                />
              ))}
            </View>
          ) : null}
        </View>
        <View style={styles.block}>
          <ReviewRow label="Situação" value="Ativo" />
          <ReviewRow label="Descrição" value={trimmedDescription || "Não informada"} />
        </View>
      </View>
    </Card>
  );
}

function ReviewRow({ label, value }) {
  return (
    <View accessibilityLabel={`${label}: ${value}`} accessible style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      <Text style={styles.rowValue}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  content: { gap: 16 },
  block: {
    gap: 10,
    padding: 14,
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  name: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.brand.deep,
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  row: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  rowLabel: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  rowValue: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    flex: 1,
    textAlign: "right",
    color: colors.palette.grey[900],
  },
});
