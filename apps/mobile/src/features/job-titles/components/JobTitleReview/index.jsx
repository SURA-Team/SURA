import { StyleSheet, Text, View } from "react-native";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import Chip from "@/components/ui/Chip";
import { jobTitleTagStyles } from "@/features/job-titles/job-title-tag-styles";
import { colors, fontVariants } from "@/theme";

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
      style={styles.card}
      title="Revise antes de cadastrar"
      variant={CARD_VARIANTS.FRAME}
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

// CARG 07.17: blocos lilás de raio 12, com 8 entre as linhas; chave cinza e
// valor semibold de 13.
const styles = StyleSheet.create({
  card: { gap: 16 },
  content: { gap: 16 },
  block: {
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  name: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.brand.deep,
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  row: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  rowLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  rowValue: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "right",
    color: colors.palette.grey[900],
  },
});
