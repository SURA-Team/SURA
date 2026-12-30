import { useCallback, useRef, useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, {
  BUTTON_DISABLED_APPEARANCES,
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import FormSection from "@/components/ui/FormSection";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import LabeledValue from "@/components/ui/LabeledValue";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import Stepper, { STEPPER_VARIANTS } from "@/components/ui/Stepper";
import useHardwareBack from "@/hooks/useHardwareBack";
import { colors, fontVariants } from "@/theme";

export const REVIEW_STEP_FORM_APPEARANCES = Object.freeze({
  DEFAULT: "default",
  // Frames do cadastro de cargo (CARG 07.14 a 07.26; SPEC-007, D18): topo,
  // textos das etapas, aviso de erro e barra de ação como no Figma.
  FRAME: "frame",
});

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
 * @param {(stepIndex: number, totalSteps: number) => string} [formatProgress]
 *   texto acima do indicador de etapas, como "Etapa 1 de 2 · cerca de 2 min"
 *   (seção 4.5; SPEC-006, D12). Sem ele, não há texto.
 * @param {boolean} [fixedActionBar] o próprio componente rola o conteúdo e deixa
 *   os botões numa barra fixa no rodapé (SPEC-006, D12). Quem usa não o põe
 *   dentro de outra rolagem. Sem ele, os botões ficam no fim do conteúdo.
 * @param {string} [subtitle] texto abaixo do título, nas duas etapas, como no
 *   cadastro de cargo (CARG 07.14 e 07.17).
 * @param {string} [nextLabel] rótulo do botão que leva à revisão; padrão "Próximo".
 * @param {string} [nextIconRight] ícone à direita desse botão.
 * @param {string} [cancelButtonStyle] estilo do botão "Cancelar"/"Voltar";
 *   padrão contornado.
 * @param {(values, { onEditData, isSubmitting }) => ReactNode} [renderReview]
 *   conteúdo próprio da etapa "Revisão", no lugar da lista de `describeReview`.
 *   `onEditData` volta à etapa "Dados", como o "Editar dados" do SET 06.24.
 * @param {ReactNode} [banner] aviso no topo do conteúdo, como a faixa de sem
 *   conexão do cadastro de cargo (SPEC-007, D8).
 * @param {boolean} [submitDisabled] deixa o botão de envio indisponível
 *   enquanto a faixa pede (SPEC-007, D8).
 *
 * @param {(errors: object) => string | null} [formatNotice] aviso acima dos
 *   campos conforme os erros; padrão "Corrija o(s) campo(s) destacado(s)…".
 *
 * Aparência dos frames de cargo (CARG 07.14 a 07.26), ligada por quem usa:
 * @param {"default" | "frame"} [appearance] `REVIEW_STEP_FORM_APPEARANCES`:
 *   topo, etapas, aviso de erro do envio (entre o topo e as etapas, CARG
 *   07.22) e barra de ação dos frames.
 * @param {"nodes" | "bars"} [stepperVariant] `STEPPER_VARIANTS` do indicador.
 * @param {string} [progressHint] texto à direita de `formatProgress`, como
 *   "cerca de 1 min".
 * @param {string} [backIconColor] cor da seta do "Voltar" do topo.
 * @param {"faded" | "neutral"} [disabledAppearance] botão de envio
 *   indisponível (`BUTTON_DISABLED_APPEARANCES`).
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
  formatProgress,
  fixedActionBar = false,
  subtitle,
  nextLabel = "Próximo",
  nextIconRight,
  cancelButtonStyle = BUTTON_STYLES.OUTLINE,
  renderReview,
  banner,
  submitDisabled = false,
  stepperVariant = STEPPER_VARIANTS.NODES,
  progressHint,
  backIconColor,
  disabledAppearance = BUTTON_DISABLED_APPEARANCES.FADED,
  formatNotice = noticeOf,
  appearance = REVIEW_STEP_FORM_APPEARANCES.DEFAULT,
}) {
  const isFrame = appearance === REVIEW_STEP_FORM_APPEARANCES.FRAME;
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
    // Durante o envio, voltar fica indisponível também pelo cabeçalho e pelo
    // botão do sistema (SPEC-007, D9; CARG 07.20).
    if (isSubmittingRef.current) return;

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

  const actions = (
    <View style={styles.actions}>
      <Button
        buttonStyle={cancelButtonStyle}
        disabled={isSubmitting}
        label={isReview ? "Voltar" : "Cancelar"}
        onPress={isReview ? goBack : onCancel}
        size={BUTTON_SIZES.LARGE}
        // Na barra fixa (CARG 07.14 a 07.17), "Cancelar"/"Voltar" fica do
        // tamanho do texto e o botão principal ocupa o resto, sem cortar
        // "Continuar: Revisão" na largura do celular.
        style={[
          fixedActionBar ? styles.fixedSecondaryButton : styles.actionButton,
          isFrame && (fixedActionBar ? frameStyles.secondaryButton : frameStyles.button),
          isSubmitting && (isFrame ? frameStyles.unavailable : styles.dimmed),
        ]}
        textStyle={[
          styles.actionText,
          isFrame && frameStyles.buttonText,
          // CARG 07.20: "Voltar" indisponível só com o texto cinza.
          isFrame && isSubmitting && frameStyles.unavailableText,
        ]}
      />
      <Button
        disabled={isReview && submitDisabled}
        disabledAppearance={disabledAppearance}
        iconRight={isReview ? undefined : nextIconRight}
        label={isReview ? submitLabel : nextLabel}
        loading={isSubmitting}
        loadingLabel="Enviando…"
        onPress={isReview ? handleSubmit : goToReview}
        shrinkLabel={isFrame}
        size={BUTTON_SIZES.LARGE}
        style={[styles.actionButton, isFrame && frameStyles.primaryButton]}
        textStyle={[styles.actionText, isFrame && frameStyles.buttonText]}
      />
    </View>
  );

  const submitNotice = submitError ? (
    <InlineNotice
      appearance={isFrame ? NOTICE_APPEARANCES.FRAME : NOTICE_APPEARANCES.DEFAULT}
      message={submitError}
    />
  ) : null;

  const content = (
    <>
      <PageHeading
        appearance={isFrame ? PAGE_HEADING_APPEARANCES.FRAME : PAGE_HEADING_APPEARANCES.DEFAULT}
        backIconColor={backIconColor}
        onBack={goBack}
        subtitle={subtitle}
        title={title}
      />
      {banner ?? null}
      {/* CARG 07.22: nos frames, a falha do envio fica entre o topo e as etapas. */}
      {isFrame ? submitNotice : null}
      <View
        style={stepperVariant === STEPPER_VARIANTS.BARS ? styles.barsGroup : styles.nodesGroup}
      >
        {formatProgress ? (
          <View style={styles.progressRow}>
            <Text style={[styles.progress, isFrame && frameStyles.progress]}>
              {formatProgress(currentStep, STEPS.length)}
            </Text>
            {progressHint ? (
              <Text style={[styles.progressHint, isFrame && frameStyles.progressHint]}>
                {progressHint}
              </Text>
            ) : null}
          </View>
        ) : null}
        <Stepper
          currentStep={currentStep}
          furthestStep={currentStep}
          onStepPress={(step) => (step === 0 ? goToStep(0) : goToReview())}
          steps={STEPS}
          variant={stepperVariant}
        />
      </View>

      {isReview && renderReview ? (
        renderReview(values, { onEditData: () => goToStep(0), isSubmitting })
      ) : isReview ? (
        <FormSection description={reviewDescription} title={reviewTitle}>
          {describeReview(values).map(([label, value]) => (
            <LabeledValue key={label} label={label} value={value} />
          ))}
        </FormSection>
      ) : (
        renderDataStep({
          values,
          errors,
          notice: formatNotice(errors),
          onChange: updateValue,
        })
      )}

      {isFrame ? null : submitNotice}
    </>
  );

  if (!fixedActionBar) {
    return (
      <View style={styles.container}>
        {content}
        {actions}
      </View>
    );
  }

  // Barra de ação fixa enquanto o formulário rola, como no cadastro de
  // propriedade (PROP 02.1; SPEC-006, D12).
  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={[styles.scrollContent, isFrame && frameStyles.scrollContent]}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        {content}
      </KeyboardAwareScrollView>
      <View style={[styles.actionBar, isFrame && frameStyles.actionBar]}>
        <View style={styles.actionBarContent}>{actions}</View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16, paddingBottom: 20 },
  screen: { flex: 1 },
  scrollContent: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    paddingBottom: 20,
    gap: 16,
  },
  // "Etapa X de 2 · cerca de 2 min" (seção 4.5).
  progress: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    color: colors.brand.deep,
  },
  progressRow: {
    flexDirection: "row",
    alignItems: "baseline",
    justifyContent: "space-between",
    gap: 12,
  },
  progressHint: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    color: colors.palette.grey[600],
  },
  // Texto e barras juntos, como no frame (CARG 07.14).
  barsGroup: { gap: 8 },
  // Mesmo espaço do conteúdo entre o texto e os círculos, como antes.
  nodesGroup: { gap: 16 },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -4 },
    shadowOpacity: 0.08,
    shadowRadius: 16,
    elevation: 8,
  },
  actionBarContent: { width: "100%", maxWidth: 720, alignSelf: "center" },
  actions: { flexDirection: "row", gap: 12 },
  actionButton: { flex: 1, borderRadius: 8 },
  fixedSecondaryButton: { flexGrow: 0, flexShrink: 0, paddingHorizontal: 20, borderRadius: 8 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  dimmed: { opacity: 0.5 },
});

// `REVIEW_STEP_FORM_APPEARANCES.FRAME` (CARG 07.14 a 07.26).
const frameStyles = StyleSheet.create({
  // 11 acima do "Voltar", que tem a própria linha de 44.
  scrollContent: { paddingTop: 11 },
  progress: { lineHeight: 18 },
  progressHint: { ...fontVariants.inter.medium, lineHeight: 18 },
  actionBar: { shadowOffset: { width: 0, height: -2 }, shadowOpacity: 0.06, shadowRadius: 8, elevation: 4 },
  button: { borderRadius: 12 },
  // "Cancelar"/"Voltar" do tamanho do texto: 12 de cada lado.
  secondaryButton: { paddingHorizontal: 12, borderRadius: 12 },
  // Com o rótulo que encolhe, "Continuar: Revisão" cabe com a letra grande do celular.
  primaryButton: { paddingHorizontal: 12, borderRadius: 12 },
  buttonText: { fontSize: 16, lineHeight: 20 },
  unavailable: { opacity: 1 },
  unavailableText: { color: colors.palette.grey[400] },
});
