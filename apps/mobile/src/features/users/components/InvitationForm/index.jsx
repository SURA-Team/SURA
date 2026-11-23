import { Pressable, StyleSheet, Text, View } from "react-native";
import FormSection from "@/components/ui/FormSection";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import SelectField from "@/components/ui/SelectField";
import TextField from "@/components/ui/TextField";
import LockedField from "@/features/users/components/LockedField";
import {
  INVITATION_FIELDS,
  describeLockedFields,
  getInvitationChoices,
  getLockedFields,
} from "@/features/users/invitation-form-model";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Bloco "Dados do convite" (USR 02.1 e 02.7): os cinco campos, com os travados
 * pelo escopo já preenchidos.
 *
 * @param {Record<string, { message: string, tone?: string, hint?: string,
 *   showPendingInvitationsLink?: boolean, showJobTitleRolesLink?: boolean }>}
 *   errors recusas por campo.
 * @param {boolean} disabled durante o envio: campos esmaecidos e sem edição.
 * @param {() => void} [onOpenJobTitleRoles] abre os perfis do cargo em
 *   Vínculos → Cargos; sem ele, o link "Vincular perfis ao cargo" não aparece.
 */
export default function InvitationForm({
  values,
  errors,
  options,
  disabled,
  onChange,
  onOpenPendingInvitations,
  onOpenJobTitleRoles,
}) {
  const scope = options.scope ?? {};
  const locked = getLockedFields(scope);
  const lockedDescription = describeLockedFields(scope);
  const choices = getInvitationChoices(options.properties, values);
  const emailError = errors.email;
  const jobTitleError = errors[INVITATION_FIELDS.JOB_TITLE];

  function selectOrLocked({ field, label, placeholder, items, selected, lockedNote }) {
    if (locked[field]) {
      return (
        <LockedField label={label} note={lockedNote} value={selected?.name ?? ""} />
      );
    }

    return (
      <SelectField
        error={errors[field]?.message}
        label={label}
        onChange={(value) => onChange(field, value)}
        options={items}
        placeholder={placeholder}
        value={values[field] || undefined}
      />
    );
  }

  return (
    <FormSection description="Informe onde o colaborador vai trabalhar." title="Dados do convite">
      {lockedDescription ? (
        <InlineAlert
          description={lockedDescription}
          title="Alguns campos estão travados"
          tone={ALERT_TONES.INFO}
        />
      ) : null}

      <View pointerEvents={disabled ? "none" : "auto"} style={[styles.fields, disabled && styles.dimmed]}>
        <View style={styles.fieldGroup}>
          <TextField
            autoCapitalize="none"
            autoComplete="email"
            autoCorrect={false}
            editable={!disabled}
            error={emailError?.message}
            errorTone={emailError?.tone}
            inputMode="email"
            keyboardType="email-address"
            label="E-mail do colaborador"
            onChangeText={(text) => onChange(INVITATION_FIELDS.EMAIL, text)}
            placeholder="nome@exemplo.com"
            value={values.email}
          />
          {emailError?.hint ? <Text style={styles.warningHint}>{emailError.hint}</Text> : null}
          {emailError?.showPendingInvitationsLink ? (
            <Pressable
              accessibilityRole="link"
              hitSlop={8}
              onPress={onOpenPendingInvitations}
              style={styles.linkButton}
            >
              <Text style={styles.link}>Ver convites pendentes</Text>
            </Pressable>
          ) : null}
        </View>

        {selectOrLocked({
          field: INVITATION_FIELDS.PROPERTY,
          items: choices.properties,
          label: "Propriedade",
          lockedNote: "Definida pelo escopo da sua permissão.",
          placeholder: "Selecione a propriedade",
          selected: choices.property,
        })}

        {selectOrLocked({
          field: INVITATION_FIELDS.SECTOR,
          items: choices.sectors,
          label: "Setor",
          lockedNote: "Definido pelo escopo da sua permissão.",
          placeholder: values.propertyId ? "Selecione o setor" : "Escolha a propriedade primeiro",
          selected: choices.sector,
        })}

        <View style={styles.fieldGroup}>
          {selectOrLocked({
            field: INVITATION_FIELDS.JOB_TITLE,
            items: choices.jobTitles,
            label: "Cargo",
            placeholder: values.sectorId ? "Selecione o cargo" : "Escolha o setor primeiro",
            selected: choices.jobTitle,
          })}
          {jobTitleError?.showJobTitleRolesLink && onOpenJobTitleRoles ? (
            <Pressable
              accessibilityRole="link"
              hitSlop={8}
              onPress={onOpenJobTitleRoles}
              style={styles.linkButton}
            >
              <Text style={styles.link}>Vincular perfis ao cargo</Text>
            </Pressable>
          ) : null}
        </View>

        <TextField
          editable={!disabled}
          error={errors.admissionDate?.message}
          hint="De 01/01/2000 até hoje."
          keyboardType="number-pad"
          label="Data de admissão"
          maxLength={10}
          onChangeText={(text) => onChange(INVITATION_FIELDS.ADMISSION_DATE, text)}
          placeholder="dd/mm/aaaa"
          value={values.admissionDate}
        />
      </View>
    </FormSection>
  );
}

const styles = StyleSheet.create({
  fields: { gap: 16 },
  dimmed: { opacity: 0.55 },
  fieldGroup: { gap: 6 },
  warningHint: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  linkButton: { alignSelf: "flex-start", minHeight: 32, justifyContent: "center" },
  link: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
    textDecorationLine: "underline",
  },
});
