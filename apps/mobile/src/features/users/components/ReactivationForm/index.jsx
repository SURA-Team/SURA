import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import FormSection from "@/components/ui/FormSection";
import Icon from "@/components/ui/Icon";
import SelectField from "@/components/ui/SelectField";
import { FIELD_APPEARANCES } from "@/components/ui/TextField";
import {
  CorrectionNotice,
  FieldLink,
  SingleStep,
} from "@/features/users/components/InvitationForm";
import JobTitleSheet from "@/features/users/components/JobTitleSheet";
import UserSummaryCard from "@/features/users/components/UserSummaryCard";
import { getUserStatusPresentation } from "@/features/users/user-presentation";
import { REQUIRED_NOTICE, getReactivationChoices } from "@/features/users/user-reactivation";
import { colors, fontVariants } from "@/theme";

/**
 * Formulário da reativação em etapa única (USR 16.04, 16.05, 16.08, 16.10 e
 * 16.11): só o vínculo novo. O vínculo antigo não aparece, porque o contrato não
 * o devolve (DEC-072 q3).
 *
 * @param {{ properties: object[] }} options `getReactivationOptions`.
 * @param {Record<string, { message: string, showJobTitleRolesLink?: boolean }>}
 *   errors recusas por campo.
 * @param {boolean} disabled durante o envio: campos sem edição (USR 16.08).
 * @param {() => void} [onOpenJobTitleRoles] abre os perfis do cargo em
 *   Vínculos → Cargos; sem ele, o link "Vincular perfis ao cargo" não aparece.
 */
export default function ReactivationForm({
  user,
  form,
  errors,
  options,
  disabled,
  onChange,
  onOpenJobTitleRoles,
}) {
  const [isJobTitleOpen, setIsJobTitleOpen] = useState(false);
  const choices = getReactivationChoices(options.properties, form);
  // Sem `users.personalData.read`, o servidor manda o e-mail mascarado (ADR-055).
  const email = user.email ?? user.maskedEmail;

  return (
    <View style={styles.container}>
      <SingleStep />

      <UserSummaryCard meta={getUserStatusPresentation(user.status).label} user={user} />

      <FormSection
        appearance={FIELD_APPEARANCES.FRAME}
        description="A pessoa não volta automaticamente para onde trabalhava. Escolha onde ela vai trabalhar agora."
        title="Onde vai trabalhar"
      >
        {/* O USR 16.10 traz o aviso; o de um só campo recusado (USR 16.11), não. */}
        {Object.keys(errors).length > 1 ? <CorrectionNotice message={REQUIRED_NOTICE} /> : null}

        <View pointerEvents={disabled ? "none" : "auto"} style={styles.fields}>
          <SelectField
            appearance={FIELD_APPEARANCES.FRAME}
            error={errors.propertyId?.message}
            label="Propriedade"
            onChange={(value) => onChange("propertyId", value)}
            options={choices.properties}
            placeholder="Selecione a propriedade"
            value={form.propertyId || undefined}
          />
          <SelectField
            appearance={FIELD_APPEARANCES.FRAME}
            error={errors.sectorId?.message}
            label="Setor"
            onChange={(value) => onChange("sectorId", value)}
            options={choices.sectors}
            placeholder="Selecione o setor"
            value={form.sectorId || undefined}
          />
          <View style={styles.fieldGroup}>
            <SelectField
              appearance={FIELD_APPEARANCES.FRAME}
              error={errors.jobTitleId?.message}
              expanded={isJobTitleOpen}
              label="Cargo"
              onOpen={() => setIsJobTitleOpen(true)}
              options={choices.jobTitles}
              placeholder="Selecione o cargo"
              value={form.jobTitleId || undefined}
            />
            {errors.jobTitleId?.showJobTitleRolesLink && onOpenJobTitleRoles ? (
              <FieldLink label="Vincular perfis ao cargo" onPress={onOpenJobTitleRoles} />
            ) : null}
          </View>
        </View>
      </FormSection>

      <View style={styles.notice}>
        <Icon color={colors.brand.deep} name="info" size={20} />
        <Text style={styles.noticeText}>
          {`Ao reativar, enviamos uma nova senha temporária para ${email}. A senha antiga não volta a valer.`}
        </Text>
      </View>

      <JobTitleSheet
        onClose={() => setIsJobTitleOpen(false)}
        onConfirm={(value) => {
          setIsJobTitleOpen(false);
          onChange("jobTitleId", value);
        }}
        options={choices.jobTitles}
        propertyName={choices.property?.name}
        sectorName={choices.sector?.name}
        value={form.jobTitleId || undefined}
        visible={isJobTitleOpen}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  fields: { gap: 16 },
  fieldGroup: { gap: 6 },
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
});
