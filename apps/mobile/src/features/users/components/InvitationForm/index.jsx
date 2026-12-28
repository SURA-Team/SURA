import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FormSection from "@/components/ui/FormSection";
import Icon from "@/components/ui/Icon";
import SelectField from "@/components/ui/SelectField";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import JobTitleSheet from "@/features/users/components/JobTitleSheet";
import LockedField from "@/features/users/components/LockedField";
import OptionsLoadingField from "@/features/users/components/OptionsLoadingField";
import {
  INVITATION_FIELDS,
  describeLockedFields,
  getInvitationChoices,
  getLockedFields,
} from "@/features/users/invitation-form-model";
import {
  OPTIONS_STATE,
  OPTIONS_TEXTS,
  getEmptyOptionFields,
  isOptionsBlocked,
} from "@/features/users/structure-options-state";
import { colors, fontVariants } from "@/theme";

/** Aviso no topo do bloco: campos travados (USR 15.19) e correção (USR 15.23). */
function FormNotice({ title, description }) {
  return (
    <View style={styles.notice}>
      <Icon color={colors.brand.deep} name="info" size={20} />
      <View style={styles.noticeTexts}>
        <Text style={styles.noticeTitle}>{title}</Text>
        <Text style={styles.noticeDescription}>{description}</Text>
      </View>
    </View>
  );
}

/** Aviso de campos por corrigir no topo do cartão (USR 15.23 e 16.10). */
export function CorrectionNotice({ message = "Corrija os campos destacados para enviar." }) {
  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole="alert"
      style={[styles.notice, styles.correction]}
    >
      <Icon color={colors.wireframe.alertErrorText} name="alert-circle" size={20} />
      <Text style={styles.correctionText}>{message}</Text>
    </View>
  );
}

export function FieldLink({ label, onPress }) {
  return (
    <Pressable accessibilityRole="link" hitSlop={12} onPress={onPress} style={styles.linkButton}>
      <Text style={styles.link}>{label}</Text>
    </Pressable>
  );
}

/** "Etapa única · cerca de 1 min" (USR 15.17 e 16.04). */
export function SingleStep() {
  return (
    <View style={styles.step}>
      <Text style={styles.stepName}>Etapa única</Text>
      <Text style={styles.stepTime}>cerca de 1 min</Text>
    </View>
  );
}

/**
 * Formulário do convite em etapa única (USR 15.17 a 15.20 e 15.23 a 15.30): os
 * cinco campos, com os travados pelo escopo já preenchidos. Não guarda
 * rascunho (DEC-099).
 *
 * @param {{ propertyId?: string, sectorId?: string }} scope o que o escopo da
 *   permissão fixa (`resolveInvitationScope`).
 * @param {Record<string, { message: string, hint?: string,
 *   showPendingInvitationsLink?: boolean, showReactivateAction?: boolean,
 *   showJobTitleRolesLink?: boolean }>} errors recusas por campo.
 * @param {boolean} disabled durante o envio: campos sem edição (USR 15.32).
 * @param {() => void} [onOpenJobTitleRoles] abre os perfis do cargo em
 *   Vínculos → Cargos; sem ele, o link "Vincular perfis ao cargo" não aparece.
 * @param {string} [optionsState] `OPTIONS_STATE` das opções do servidor
 *   (SPEC-019): carregando, os três campos mostram o esqueleto (USR 19.05);
 *   indisponíveis ou sem internet, ficam travados como "Indisponível" (USR 19.06
 *   e 19.07). O campo sem opção no alcance fica travado com "Nenhuma opção
 *   disponível" (USR 19.22, DEC-070).
 * @param {() => void} [onReactivateInactive] "Reativar usuário" no e-mail de
 *   usuário inativo (USR 15.30). É da SPEC-016, que confere
 *   `users.users.reactivate`; sem ele, nenhuma ação de reativar aparece.
 */
export default function InvitationForm({
  values,
  errors,
  options,
  scope,
  disabled,
  onChange,
  onOpenPendingInvitations,
  onOpenJobTitleRoles,
  onReactivateInactive,
  optionsState = OPTIONS_STATE.READY,
}) {
  const [isJobTitleOpen, setIsJobTitleOpen] = useState(false);
  const locked = getLockedFields(scope);
  const lockedDescription = describeLockedFields(scope);
  const choices = getInvitationChoices(options?.properties ?? [], values);
  const isLoadingOptions = optionsState === OPTIONS_STATE.LOADING;
  const isBlocked = isOptionsBlocked(optionsState);
  const emptyFields =
    optionsState === OPTIONS_STATE.READY ? getEmptyOptionFields(choices, values) : {};
  const showsJobTitleState =
    isLoadingOptions || isBlocked || Boolean(emptyFields[INVITATION_FIELDS.JOB_TITLE]);
  const emailError = errors[INVITATION_FIELDS.EMAIL];
  const jobTitleError = errors[INVITATION_FIELDS.JOB_TITLE];

  function selectOrLocked({ field, label, placeholder, items, selected, lockedNote, emptyNote }) {
    // A mensagem fica só abaixo do último dos três campos, o cargo (USR 19.05).
    if (isLoadingOptions && !locked[field]) {
      return (
        <OptionsLoadingField label={label} showsMessage={field === INVITATION_FIELDS.JOB_TITLE} />
      );
    }
    if (isBlocked && !locked[field]) {
      return <LockedField label={label} value={OPTIONS_TEXTS.unavailableValue} />;
    }
    if (emptyFields[field]) {
      return <LockedField label={label} note={emptyNote} value={OPTIONS_TEXTS.noOptions} />;
    }
    if (locked[field]) {
      return (
        <LockedField
          error={errors[field]?.message}
          label={label}
          note={lockedNote}
          value={selected?.name ?? ""}
        />
      );
    }

    return (
      <SelectField
        appearance={FIELD_APPEARANCES.FRAME}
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
    <View style={styles.container}>
      <SingleStep />

      <FormSection
        appearance={FIELD_APPEARANCES.FRAME}
        description="Informe onde o colaborador vai trabalhar."
        title="Dados do convite"
      >
        {/* O USR 15.23 traz o aviso com mais de um campo em erro; os de um só
            campo (USR 15.24 a 15.30) não o mostram. */}
        {Object.keys(errors).length > 1 ? <CorrectionNotice /> : null}
        {lockedDescription ? (
          <FormNotice
            description={lockedDescription}
            title="Alguns campos não podem ser mudados"
          />
        ) : null}

        <View pointerEvents={disabled ? "none" : "auto"} style={styles.fields}>
          <View style={styles.fieldGroup}>
            <TextField
              appearance={FIELD_APPEARANCES.FRAME}
              autoCapitalize="none"
              autoComplete="email"
              autoCorrect={false}
              editable={!disabled}
              error={emailError?.message}
              inputMode="email"
              keyboardType="email-address"
              label="E-mail do colaborador"
              onChangeText={(text) => onChange(INVITATION_FIELDS.EMAIL, text)}
              placeholder="nome@exemplo.com"
              value={values.email}
            />
            {emailError?.hint ? <Text style={styles.hint}>{emailError.hint}</Text> : null}
            {emailError?.showPendingInvitationsLink ? (
              <FieldLink label="Ver convites pendentes" onPress={onOpenPendingInvitations} />
            ) : null}
            {emailError?.showReactivateAction && onReactivateInactive ? (
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label="Reativar usuário"
                onPress={onReactivateInactive}
                size={BUTTON_SIZES.LARGE}
                style={styles.reactivate}
                textStyle={styles.reactivateText}
              />
            ) : null}
          </View>

          {selectOrLocked({
            field: INVITATION_FIELDS.PROPERTY,
            items: choices.properties,
            label: "Propriedade",
            lockedNote: "Definida pela sua permissão.",
            placeholder: "Selecione a propriedade",
            selected: choices.property,
          })}

          {selectOrLocked({
            field: INVITATION_FIELDS.SECTOR,
            items: choices.sectors,
            label: "Setor",
            lockedNote: "Definido pela sua permissão.",
            placeholder: "Selecione o setor",
            selected: choices.sector,
          })}

          {showsJobTitleState ? (
            selectOrLocked({
              emptyNote: OPTIONS_TEXTS.noLowerJobTitles,
              field: INVITATION_FIELDS.JOB_TITLE,
              label: "Cargo",
            })
          ) : (
            <View style={styles.fieldGroup}>
              <SelectField
                appearance={FIELD_APPEARANCES.FRAME}
                error={jobTitleError?.message}
                expanded={isJobTitleOpen}
                label="Cargo"
                onOpen={() => setIsJobTitleOpen(true)}
                options={choices.jobTitles}
                placeholder="Selecione o cargo"
                value={values.jobTitleId || undefined}
              />
              {jobTitleError?.showJobTitleRolesLink && onOpenJobTitleRoles ? (
                <FieldLink label="Vincular perfis ao cargo" onPress={onOpenJobTitleRoles} />
              ) : null}
            </View>
          )}

          <TextField
            appearance={FIELD_APPEARANCES.FRAME}
            editable={!disabled}
            error={errors[INVITATION_FIELDS.ADMISSION_DATE]?.message}
            keyboardType="number-pad"
            label="Data de admissão"
            maxLength={10}
            onChangeText={(text) => onChange(INVITATION_FIELDS.ADMISSION_DATE, text)}
            placeholder="dd/mm/aaaa"
            value={values.admissionDate}
          />
        </View>
      </FormSection>

      <JobTitleSheet
        onClose={() => setIsJobTitleOpen(false)}
        onConfirm={(value) => {
          setIsJobTitleOpen(false);
          onChange(INVITATION_FIELDS.JOB_TITLE, value);
        }}
        options={choices.jobTitles}
        propertyName={choices.property?.name}
        sectorName={choices.sector?.name}
        value={values.jobTitleId || undefined}
        visible={isJobTitleOpen}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  step: { flexDirection: "row", justifyContent: "space-between", gap: 8 },
  stepName: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 18,
    color: colors.brand.deep,
  },
  stepTime: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 18,
    color: colors.palette.grey[600],
  },
  notice: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  noticeTexts: { flex: 1, gap: 4 },
  noticeTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.deep,
  },
  noticeDescription: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.deep,
  },
  correction: { backgroundColor: colors.wireframe.alertErrorSurface },
  correctionText: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.wireframe.alertErrorText,
  },
  fields: { gap: 16 },
  fieldGroup: { gap: 6 },
  hint: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  linkButton: { alignSelf: "flex-start" },
  link: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  reactivate: { borderWidth: 1.5, borderRadius: 12 },
  reactivateText: { ...fontVariants.inter.semiBold, lineHeight: 20 },
});
