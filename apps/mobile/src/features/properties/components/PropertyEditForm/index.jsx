import { useCallback, useEffect, useRef, useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Button, {
  BUTTON_DISABLED_APPEARANCES,
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import SelectField from "@/components/ui/SelectField";
import { FIELD_APPEARANCES, HINT_TONES } from "@/components/ui/TextField";
import PropertyAddressStep from "@/features/properties/components/PropertyAddressStep";
import PropertyContactStep from "@/features/properties/components/PropertyContactStep";
import PropertyDataStep from "@/features/properties/components/PropertyDataStep";
import PropertyPhotoStep from "@/features/properties/components/PropertyPhotoStep";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import { cancelPhotoUploads } from "@/features/properties/photo-upload-sequence";
import { propertyEditDiscardChangesDialog } from "@/features/properties/property-dialogs";
import {
  PROPERTY_FIELD_MESSAGES,
  findStepByField,
  getFormErrorNotice,
  hasStepChanges,
  mergeStepValues,
  PROPERTY_EDIT_SECTIONS,
  REVISION_MARKS,
  getRevisionMarks,
  readSubmitError,
  validatePropertyFormStep,
} from "@/features/properties/property-form-model";
import usePropertyAddressLookup, {
  isZipCodeIncomplete,
} from "@/features/properties/use-property-address-lookup";
import useHardwareBack from "@/hooks/useHardwareBack";
import { colors, fontVariants } from "@/theme";

const STEP_COMPONENTS = [
  PropertyDataStep,
  PropertyAddressStep,
  PropertyContactStep,
  PropertyPhotoStep,
];

const SECTION_OPTIONS = PROPERTY_EDIT_SECTIONS.map((section) => ({
  label: section.label,
  value: section.key,
}));

// Destaque dos campos ao revisar sobre a versão atual (HIST 12.25).
const REVISION_HINTS = Object.freeze({
  [REVISION_MARKS.CURRENT]: Object.freeze({
    hint: "Valor atual, alterado por outra pessoa.",
    hintTone: HINT_TONES.DEFAULT,
  }),
  [REVISION_MARKS.KEPT]: Object.freeze({
    hint: "Sua alteração foi mantida.",
    hintTone: HINT_TONES.KEPT,
  }),
});

function findSection(key) {
  return (
    PROPERTY_EDIT_SECTIONS.find((section) => section.key === key) ??
    PROPERTY_EDIT_SECTIONS[0]
  );
}

/**
 * Edição de uma propriedade, uma seção por vez (PROP 05.29 a 05.48), com o
 * seletor "O que editar" (DEC-062 q2) e a barra de ações fixa no rodapé, com
 * "Salvando…" durante o envio (PROP 13.15 a 13.17; DEC-082 q2; SPEC-005,
 * FR-027).
 *
 * Em vez de percorrer as quatro etapas do cadastro até o fim, o usuário escolhe
 * a seção que quer mudar e a salva ali mesmo. Só a seção aberta pode ter
 * alterações pendentes: trocar de seção com algo por salvar pede uma decisão
 * antes, para nada ser perdido nem enviado sem querer.
 *
 * @param {object} savedValues o que está gravado, já no formato do formulário.
 *   Quando muda — depois de salvar —, o formulário recomeça a partir dele.
 * @param {string} section chave da seção aberta (`PROPERTY_EDIT_SECTIONS`).
 * @param {(values: object) => Promise<void>} onSubmit recebe a propriedade
 *   inteira, com só a seção aberta alterada. Rejeitar mostra o erro na tela.
 * @param {object} [restoredDraft] valores a pôr no formulário por cima do que
 *   está gravado, como em "Revisar com a versão mais nova" depois do conflito
 *   (SPEC-005, D10). Cada objeto novo é aplicado uma vez.
 * @param {{ values: object, marks: object }} [revision] `buildRevision`: a seção
 *   aberta está em revisão sobre a versão atual, com os campos destacados e sem
 *   o seletor nem o rodapé (HIST 12.25).
 * @param {React.ReactNode} [header] o que vem antes do seletor, na mesma
 *   rolagem: título, avisos e o resumo da propriedade.
 */
export default function PropertyEditForm({
  options,
  savedValues,
  restoredDraft,
  revision = null,
  section,
  onSectionChange,
  onSubmit,
  onCancel,
  onDirtyChange,
  propertyId,
  header,
}) {
  const [values, setValues] = useState(savedValues);
  const [valuesSource, setValuesSource] = useState(savedValues);
  const [errors, setErrors] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  // O estado só chega ao botão na próxima renderização; um toque duplo antes
  // disso enviaria a seção duas vezes.
  const isSubmittingRef = useRef(false);
  const [submitError, setSubmitError] = useState("");
  const [pendingSection, setPendingSection] = useState(null);
  // Abrir a seção não consulta o CEP; só mudá-lo consulta (seção 5.2.1).
  const addressLookup = usePropertyAddressLookup();
  const isAddressBlocked = addressLookup.isLookingUp || isZipCodeIncomplete(values.zipCode);

  const [draftSource, setDraftSource] = useState(null);

  // Depois de salvar, o que foi gravado passa a ser o ponto de partida.
  if (savedValues !== valuesSource) {
    setValuesSource(savedValues);
    setValues(savedValues);
    setErrors({});
  }

  // O rascunho revisado sobre a versão atual entra por cima dela.
  if (restoredDraft && restoredDraft !== draftSource) {
    setDraftSource(restoredDraft);
    setValues(restoredDraft);
    setErrors({});
  }

  const { step } = findSection(section);
  const StepComponent = STEP_COMPONENTS[step];
  const isDirty = hasStepChanges(step, values, savedValues);

  useEffect(() => {
    onDirtyChange?.(isDirty);
  }, [isDirty, onDirtyChange]);

  /** Aceita `(campo, valor)` ou um objeto com vários campos de uma vez. */
  function updateValue(fieldOrPatch, value) {
    const patch =
      typeof fieldOrPatch === "string"
        ? { [fieldOrPatch]: value }
        : fieldOrPatch;

    setSubmitError("");
    setErrors((current) => {
      const touched = Object.keys(patch).filter((field) => current[field]);
      if (touched.length === 0) return current;

      const next = { ...current };
      touched.forEach((field) => delete next[field]);
      return next;
    });
    setValues((current) => ({ ...current, ...patch }));
  }

  function openSection(nextSection) {
    Keyboard.dismiss();
    // O envio da foto em andamento é descartado com o resto da seção: o
    // resultado dele não pode mudar a foto depois.
    cancelPhotoUploads();
    setValues(savedValues);
    setErrors({});
    setSubmitError("");
    addressLookup.reset();
    onSectionChange(nextSection);
  }

  function handleSectionChange(nextSection) {
    if (nextSection === section) return;

    if (isDirty) setPendingSection(nextSection);
    else openSection(nextSection);
  }

  async function handleSubmit() {
    if (isSubmittingRef.current) return;

    const stepErrors = validatePropertyFormStep(step, values);

    // Na edição, faltar o principal quer dizer que ele foi retirado (PROP 13.12).
    if (stepErrors.managers === PROPERTY_FIELD_MESSAGES.managersPrimary) {
      stepErrors.managers = PROPERTY_FIELD_MESSAGES.managersPrimaryRemoved;
    }

    if (Object.keys(stepErrors).length > 0) {
      setErrors(stepErrors);
      return;
    }

    Keyboard.dismiss();
    setErrors({});
    setSubmitError("");
    isSubmittingRef.current = true;
    setIsSubmitting(true);

    try {
      // Os campos preenchidos pelo CEP continuam bloqueados depois de salvar:
      // `onSubmit` também resolve no conflito e na falta de permissão.
      await onSubmit(mergeStepValues(step, values, savedValues));
    } catch (error) {
      // Conflito e falta de permissão são pop-ups da tela (`onSubmit` resolve
      // sem lançar). Aqui chegam as recusas de campo e as falhas gerais.
      const { field, fieldMessage, message } = readSubmitError(error);

      // Só marca o campo quando ele está à vista: um campo de outra seção não
      // foi mexido aqui, e o aviso geral explica a recusa.
      if (field && findStepByField(field) === step) {
        setErrors({ [field]: fieldMessage });
      } else {
        setSubmitError(message ?? "Confira os campos preenchidos e tente de novo.");
      }
    } finally {
      isSubmittingRef.current = false;
      setIsSubmitting(false);
    }
  }

  const handleHardwareBack = useCallback(() => {
    onCancel?.();
    return true;
  }, [onCancel]);

  useHardwareBack(handleHardwareBack);

  // PROP 13.12: retirado o principal, a moldura de erro e a mensagem aparecem
  // na hora, sem esperar o salvamento; o aviso do topo continua só no envio.
  const managers = values.managers ?? [];
  const isPrimaryRemoved = managers.length > 0 && !managers.some((manager) => manager.primary);
  const shownErrors =
    isPrimaryRemoved && !errors.managers
      ? { ...errors, managers: PROPERTY_FIELD_MESSAGES.managersPrimaryRemoved }
      : errors;

  const fieldHints = Object.fromEntries(
    Object.entries(getRevisionMarks(revision, values)).map(([field, mark]) => [
      field,
      REVISION_HINTS[mark],
    ]),
  );

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        {header}

        {revision ? null : (
          <SelectField
            appearance={FIELD_APPEARANCES.FRAME}
            label="O que editar"
            onChange={handleSectionChange}
            options={SECTION_OPTIONS}
            value={section}
          />
        )}

        <StepComponent
          addressLookup={addressLookup}
          errors={shownErrors}
          fieldHints={fieldHints}
          isEditing
          notice={getFormErrorNotice(errors, { action: "salvar" })}
          onChange={updateValue}
          options={options}
          propertyId={propertyId}
          savedValues={savedValues}
          values={values}
        />

        {submitError ? (
          <InlineNotice appearance={NOTICE_APPEARANCES.FRAME} message={submitError} />
        ) : null}

        {revision ? null : (
          <Text style={styles.footnote}>As mudanças ficam no histórico da propriedade.</Text>
        )}
      </KeyboardAwareScrollView>

      {/* Barra de ações fixa (PROP 05.29 e 13.15; FR-027). */}
      <View style={styles.actionBar}>
        <View style={styles.actions}>
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            disabled={isSubmitting}
            label="Cancelar"
            onPress={onCancel}
            size={BUTTON_SIZES.LARGE}
            style={[styles.secondaryAction, isSubmitting && styles.disabledAction]}
            textStyle={[styles.actionText, isSubmitting && styles.disabledText]}
          />
          <Button
            disabled={!isDirty || isAddressBlocked}
            disabledAppearance={BUTTON_DISABLED_APPEARANCES.NEUTRAL}
            label="Salvar alterações"
            loading={isSubmitting}
            loadingLabel="Salvando…"
            onPress={handleSubmit}
            size={BUTTON_SIZES.LARGE}
            style={styles.primaryAction}
            textStyle={styles.actionText}
          />
        </View>
      </View>

      {/* PROP 05.41: trocar de seção com algo por salvar pede o descarte. */}
      <AppModal
        {...propertyEditDiscardChangesDialog(() => openSection(pendingSection))}
        onRequestClose={() => setPendingSection(null)}
        visible={Boolean(pendingSection)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 11,
    paddingBottom: 20,
    gap: 16,
  },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
  },
  actions: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  // O texto começa a 28 da borda da tela, e a borda do botão conta 1 (PROP 05.29).
  secondaryAction: { alignSelf: "auto", paddingHorizontal: 11 },
  // Ao salvar, "Cancelar" não esmaece: só o texto fica cinza (PROP 13.15).
  disabledAction: { opacity: 1 },
  primaryAction: { flex: 1, alignSelf: "auto", borderRadius: 12 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16 },
  disabledText: { color: colors.palette.grey[400] },
  footnote: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
