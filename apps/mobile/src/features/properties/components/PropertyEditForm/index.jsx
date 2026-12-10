import { useCallback, useEffect, useRef, useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import SectionSelect from "@/components/ui/SectionSelect";
import PropertyAddressStep from "@/features/properties/components/PropertyAddressStep";
import PropertyContactStep from "@/features/properties/components/PropertyContactStep";
import PropertyDataStep from "@/features/properties/components/PropertyDataStep";
import PropertyPhotoStep from "@/features/properties/components/PropertyPhotoStep";
import InlineNotice from "@/components/ui/InlineNotice";
import { discardChangesDialog } from "@/features/properties/property-dialogs";
import {
  PROPERTY_FIELD_MESSAGES,
  findStepByField,
  getFormErrorNotice,
  hasStepChanges,
  mergeStepValues,
  PROPERTY_EDIT_SECTIONS,
  readSubmitError,
  validatePropertyFormStep,
} from "@/features/properties/property-form-model";
import usePropertyAddressLookup, {
  isZipCodeIncomplete,
} from "@/features/properties/use-property-address-lookup";
import useHardwareBack from "@/hooks/useHardwareBack";
import { colors, fontVariants, typography } from "@/theme";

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

function findSection(key) {
  return (
    PROPERTY_EDIT_SECTIONS.find((section) => section.key === key) ??
    PROPERTY_EDIT_SECTIONS[0]
  );
}

/**
 * Edição de uma propriedade, uma seção por vez.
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
 */
export default function PropertyEditForm({
  options,
  savedValues,
  currentStatus,
  section,
  onSectionChange,
  onSubmit,
  onCancel,
  onDirtyChange,
  propertyId,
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

  // Depois de salvar, o que foi gravado passa a ser o ponto de partida.
  if (savedValues !== valuesSource) {
    setValuesSource(savedValues);
    setValues(savedValues);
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

  return (
    <View style={styles.container}>
      <SectionSelect
        label="Seção da edição"
        onChange={handleSectionChange}
        options={SECTION_OPTIONS}
        value={section}
      />

      <StepComponent
        addressLookup={addressLookup}
        currentStatus={currentStatus}
        errors={shownErrors}
        isEditing
        notice={getFormErrorNotice(errors)}
        onChange={updateValue}
        options={options}
        propertyId={propertyId}
        values={values}
      />

      {submitError ? <InlineNotice message={submitError} /> : null}

      <View style={styles.actions}>
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          disabled={isSubmitting}
          label="Cancelar"
          onPress={onCancel}
          size={BUTTON_SIZES.LARGE}
          style={[styles.actionButton, isSubmitting && styles.dimmed]}
          textStyle={styles.actionText}
        />
        <Button
          disabled={!isDirty || isAddressBlocked}
          label="Salvar alterações"
          loading={isSubmitting}
          loadingLabel="Enviando…"
          onPress={handleSubmit}
          size={BUTTON_SIZES.LARGE}
          style={[
            styles.actionButton,
            (!isDirty || isAddressBlocked) && !isSubmitting && styles.dimmed,
          ]}
          textStyle={styles.actionText}
        />
      </View>

      <Text style={styles.footnote}>
        As alterações serão registradas no histórico da propriedade.
      </Text>

      {/* PROP 04.8: trocar de seção com algo por salvar pede o descarte. */}
      <AppModal
        {...discardChangesDialog(() => openSection(pendingSection))}
        onRequestClose={() => setPendingSection(null)}
        visible={Boolean(pendingSection)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16, paddingBottom: 20 },
  actions: { gap: 16 },
  actionButton: { borderRadius: 8 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  dimmed: { opacity: 0.5 },
  footnote: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
});
