import { useCallback, useEffect, useRef, useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import SectionSelect from "@/components/ui/SectionSelect";
import PropertyAddressStep from "@/features/properties/components/PropertyAddressStep";
import PropertyContactStep from "@/features/properties/components/PropertyContactStep";
import PropertyDataStep from "@/features/properties/components/PropertyDataStep";
import PropertyPhotoStep from "@/features/properties/components/PropertyPhotoStep";
import {
  findStepByField,
  getSubmitErrorMessage,
  hasStepChanges,
  mergeStepValues,
  PROPERTY_EDIT_SECTIONS,
  validatePropertyFormStep,
} from "@/features/properties/property-form-model";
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
  section,
  onSectionChange,
  onSubmit,
  onCancel,
  onDirtyChange,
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

  // Depois de salvar, o que foi gravado passa a ser o ponto de partida.
  if (savedValues !== valuesSource) {
    setValuesSource(savedValues);
    setValues(savedValues);
    setErrors({});
  }

  const { step, label: sectionLabel } = findSection(section);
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
      await onSubmit(mergeStepValues(step, values, savedValues));
    } catch (error) {
      setSubmitError(
        getSubmitErrorMessage(
          error,
          "Não foi possível salvar as alterações. Tente novamente em alguns instantes.",
        ),
      );

      // Só marca o campo quando ele está à vista: um campo de outra seção não
      // foi mexido aqui, e a mensagem acima já explica a recusa.
      const field = error?.details?.field;
      if (field && findStepByField(field) === step) {
        setErrors({ [field]: error.message });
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

  return (
    <View style={styles.container}>
      <SectionSelect
        label="Seção da edição"
        onChange={handleSectionChange}
        options={SECTION_OPTIONS}
        value={section}
      />

      <StepComponent
        errors={errors}
        isEditing
        onChange={updateValue}
        options={options}
        values={values}
      />

      {submitError ? (
        <Text accessibilityLiveRegion="polite" style={styles.submitError}>
          {submitError}
        </Text>
      ) : null}

      <View style={styles.actions}>
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          disabled={isSubmitting}
          label="Cancelar"
          onPress={onCancel}
          size={BUTTON_SIZES.LARGE}
          style={styles.actionButton}
        />
        <Button
          disabled={!isDirty}
          label="Salvar alterações"
          loading={isSubmitting}
          onPress={handleSubmit}
          size={BUTTON_SIZES.LARGE}
          style={styles.actionButton}
        />
      </View>

      <Text style={styles.footnote}>
        As alterações serão registradas no histórico da propriedade.
      </Text>

      <AppModal
        description={`Há alterações não salvas em ${sectionLabel}. Salve-as antes de trocar de seção ou descarte-as para continuar.`}
        iconName="alert"
        onRequestClose={() => setPendingSection(null)}
        primaryAction={{ label: "Continuar editando" }}
        secondaryAction={{
          label: "Descartar e trocar",
          onPress: () => openSection(pendingSection),
        }}
        title="Salve antes de trocar de seção"
        visible={Boolean(pendingSection)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16, paddingBottom: 20 },
  submitError: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
    textAlign: "center",
  },
  actions: { gap: 12 },
  actionButton: { borderRadius: 8 },
  footnote: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
});
