import { Pressable, StyleSheet, Text, View } from "react-native";
import FormSection from "@/components/ui/FormSection";
import Icon from "@/components/ui/Icon";
import { FIELD_APPEARANCES } from "@/components/ui/TextField";
import SectorSummary from "@/features/sectors/components/SectorSummary";
import { describeSectorReview } from "@/features/sectors/sector-form-model";
import { colors, fontVariants } from "@/theme";

export const SECTOR_REVIEW_NOTICE =
  "O setor começa sem cargos e sem propriedades. Depois, em Vínculos, ligue o setor aos tipos de propriedade e escolha os cargos.";

/**
 * Etapa "Revisão" do cadastro de setor (SET 06.24): os dados na caixa lilás, o
 * aviso de que cargos e propriedades vêm depois e "Editar dados", que volta à
 * etapa "Dados".
 */
export default function SectorReview({ values, onEditData, isSubmitting = false }) {
  return (
    <FormSection
      appearance={FIELD_APPEARANCES.FRAME}
      description="Confira os dados. Você ainda pode voltar e corrigir."
      title="Revise antes de cadastrar"
    >
      <SectorSummary rows={describeSectorReview(values)} />
      <View style={styles.notice}>
        <Icon color={colors.brand.deep} name="info" size={20} />
        <Text style={styles.noticeText}>{SECTOR_REVIEW_NOTICE}</Text>
      </View>
      <Pressable
        accessibilityRole="button"
        accessibilityState={{ disabled: isSubmitting }}
        disabled={isSubmitting}
        onPress={onEditData}
        style={({ pressed }) => [styles.edit, (pressed || isSubmitting) && styles.dimmed]}
      >
        <Text style={styles.editText}>Editar dados</Text>
      </Pressable>
    </FormSection>
  );
}

const styles = StyleSheet.create({
  notice: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  noticeText: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.deep,
  },
  // 44 de toque: a margem desconta o respiro, porque o navegador ignora o `hitSlop`.
  edit: { alignSelf: "flex-start", paddingVertical: 12, marginVertical: -12 },
  editText: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  dimmed: { opacity: 0.5 },
});
