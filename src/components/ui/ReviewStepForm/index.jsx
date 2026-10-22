import { useCallback, useRef, useState } from "react";
import { Keyboard, StyleSheet, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import LabeledValue from "@/components/ui/LabeledValue";
import PageHeading from "@/components/ui/PageHeading";
import Stepper from "@/components/ui/Stepper";
import useHardwareBack from "@/hooks/useHardwareBack";
import { fontVariants } from "@/theme";

const STEPS = Object.freeze([
  Object.freeze({ key: "data", label: "Dados" }),
  Object.freeze({ key: "review", label: "Revisão" }),
]);

/** Aviso acima do formulário, conforme a quantidade de campos recusados. */
function noticeOf(errors) {
  const count = Object.keys(errors).length;

  if (count === 0) return null;
  return count === 1
    ? "Corrija o campo destacado para continuar."
    : "Corrija os campos destacados para continuar.";
}

/**
 * Cadastro em duas etapas, "Dados" e "Revisão" (seção 3 da especificação de
 * UX/UI de Estrutura Organizacional): o setor depois da saída da etapa
 * "Cargos" (TASK-DOC-043) e o cargo.
 *
 * "Voltar" recua uma etapa; na primeira, sai como "Cancelar". Uma recusa de
 * campo do servidor (o nome repetido, por exemplo) volta à etapa "Dados" com o
 * campo em destaque.
 *
 * @param {(props: { values, errors, notice, onChange }) => ReactNode} renderDataStep
 *   campos da etapa "Dados".
 * @param {(values) => object} validate erros no formato `{ campo: mensagem }`.
 * @param {(values) => [string, string][]} describeReview linhas da revisão.
 * @param {(error) => { field?, fieldMessage?, message? }} readSubmitError
 *   tradução da recusa do servidor.
 * @param {(values) => Promise<void>} onSubmit rejeitar mostra o erro na tela.
 */
export default function ReviewStepForm({
  title,
  initialValues,
  renderDataStep,
  validate,
  describeReview,
  readSubmitError,
  reviewTitle = "Revisão",
  reviewDescription = "Confira os dados antes de concluir.",
  submitLabel,
  onSubmit,
  onCancel,
  onDirtyChange,
}) {
  const [values, setValues] = useState(initialValues);
  const [errors, setErrors] = useState({});
  const [currentStep, setCurrentStep] = useState(0);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  // O estado só chega ao botão na próxima renderização; um toque duplo antes
  // disso enviaria o cadastro duas vezes.
  const isSubmittingRef = useRef(false);

  function updateValue(field, value) {
    setSubmitError("");
    setErrors((current) => {
      if (!current[field]) return current;

      const next = { ...current };
      delete next[field];
      return next;
    });
    setValues((current) => ({ ...current, [field]: value }));
    onDirtyChange?.(true);
  }

  function goToStep(step) {
    Keyboard.dismiss();
    setCurrentStep(step);
  }

  /** Avança só com a etapa "Dados" válida. */
  function goToReview() {
    const nextErrors = validate(values);

    setErrors(nextErrors);
    if (Object.keys(nextErrors).length === 0) goToStep(1);
  }

  async function handleSubmit() {
    if (isSubmittingRef.current) return;

    const nextErrors = validate(values);
    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      goToStep(0);
      return;
    }

    Keyboard.dismiss();
    isSubmittingRef.current = true;
    setIsSubmitting(true);
    setSubmitError("");

    try {
      await onSubmit(values);
    } catch (error) {
      const { field, fieldMessage, message } = readSubmitError(error);

      if (field) {
        setErrors({ [field]: fieldMessage });
        goToStep(0);
      } else {
        setSubmitError(message);
      }
    } finally {
      isSubmittingRef.current = false;
      setIsSubmitting(false);
    }
  }

  const goBack = useCallback(() => {
    if (currentStep > 0) {
      goToStep(currentStep - 1);
      return;
    }

    onCancel?.();
  }, [currentStep, onCancel]);

  useHardwareBack(
    useCallback(() => {
      goBack();
      return true;
    }, [goBack]),
  );

  const isReview = currentStep === 1;

  return (
    <View style={styles.container}>
      <PageHeading onBack={goBack} title={title} />
      <Stepper
        currentStep={currentStep}
        furthestStep={currentStep}
        onStepPress={(step) => (step === 0 ? goToStep(0) : goToReview())}
        steps={STEPS}
      />

      {isReview ? (
        <FormSection description={reviewDescription} title={reviewTitle}>
          {describeReview(values).map(([label, value]) => (
            <LabeledValue key={label} label={label} value={value} />
          ))}
        </FormSection>
      ) : (
        renderDataStep({
          values,
          errors,
          notice: noticeOf(errors),
          onChange: updateValue,
        })
      )}

      {submitError ? <InlineNotice message={submitError} /> : null}

      <View style={styles.actions}>
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          disabled={isSubmitting}
          label={isReview ? "Voltar" : "Cancelar"}
          onPress={isReview ? goBack : onCancel}
          size={BUTTON_SIZES.LARGE}
          style={[styles.actionButton, isSubmitting && styles.dimmed]}
          textStyle={styles.actionText}
        />
        <Button
          label={isReview ? submitLabel : "Próximo"}
          loading={isSubmitting}
          loadingLabel="Enviando…"
          onPress={isReview ? handleSubmit : goToReview}
          size={BUTTON_SIZES.LARGE}
          style={styles.actionButton}
          textStyle={styles.actionText}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16, paddingBottom: 20 },
  actions: { flexDirection: "row", gap: 12 },
  actionButton: { flex: 1, borderRadius: 8 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  dimmed: { opacity: 0.5 },
});
