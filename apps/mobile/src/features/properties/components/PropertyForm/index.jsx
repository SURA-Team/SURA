import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice from "@/components/ui/InlineNotice";
import Toast from "@/components/ui/Toast";
import DraftOfferCard from "@/features/drafts/components/DraftOfferCard";
import DraftOfflineBanner from "@/features/drafts/components/DraftOfflineBanner";
import DraftSavedBadge from "@/features/drafts/components/DraftSavedBadge";
import { DRAFT_FORM_TYPES } from "@/features/drafts/draft-form-types";
import { OFFER_BODY, SUBMIT_FAILED } from "@/features/drafts/draft-messages";
import { DISCARDED_NOTICE_MS, useFormDraft } from "@/features/drafts/useFormDraft";
import useIsOffline from "@/features/drafts/useIsOffline";
import PageHeading from "@/components/ui/PageHeading";
import StepProgress from "@/components/ui/StepProgress";
import PropertyAddressStep from "@/features/properties/components/PropertyAddressStep";
import PropertyContactStep from "@/features/properties/components/PropertyContactStep";
import PropertyDataStep from "@/features/properties/components/PropertyDataStep";
import PropertyReviewStep from "@/features/properties/components/PropertyReviewStep";
import { DRAFT_CONFIG } from "@/services/drafts/draft-config";
import {
  findFirstInvalidStep,
  findStepByField,
  getFormErrorNotice,
  INITIAL_PROPERTY_FORM_VALUES,
  PROPERTY_FORM_ESTIMATE,
  PROPERTY_FORM_STEPS,
  readSubmitError,
  validatePropertyFormStep,
} from "@/features/properties/property-form-model";
import usePropertyAddressLookup, {
  isZipCodeIncomplete,
} from "@/features/properties/use-property-address-lookup";
import useHardwareBack from "@/hooks/useHardwareBack";
import useReducedMotion from "@/hooks/useReducedMotion";
import { colors, fontVariants } from "@/theme";
import { useCallback, useRef, useState } from "react";
import {
  Animated,
  Easing,
  Keyboard,
  StyleSheet,
  useWindowDimensions,
  View,
} from "react-native";

const SLIDE_DURATION_MS = 320;
const LAST_STEP = PROPERTY_FORM_STEPS.length - 1;
const ADDRESS_STEP = PROPERTY_FORM_STEPS.findIndex((step) => step.key === "address");
const CONTACT_STEP = PROPERTY_FORM_STEPS.findIndex((step) => step.key === "contact");

// Rascunho do cadastro (SPEC-041): só os dados da propriedade, sem dado
// pessoal (DEC-127 q1). Responsáveis, telefone, e-mail, observações, foto e
// descrição ficam fora até o parecer do Jurídico (DEC-127 q2).
export const PROPERTY_DRAFT_FIELDS = Object.freeze([
  "name",
  "type",
  "document",
  "zipCode",
  "stateCode",
  "city",
  "street",
  "number",
  "complement",
  "district",
]);
const DRAFT_FIELD_SET = new Set(PROPERTY_DRAFT_FIELDS);

// Escolhidos numa lista, sem "sair do campo": gravam ao escolher (SPEC-041,
// FR-004).
const DRAFT_SELECT_FIELDS = new Set(["type", "stateCode"]);

// Fora do rascunho: se algum deles estiver preenchido, "Cancelar" pergunta
// antes de sair, porque eles se perderiam (DEC-129).
export const PROPERTY_FIELDS_OUTSIDE_DRAFT = Object.freeze([
  "managers",
  "phone",
  "email",
  "notes",
  "photo",
  "photoDescription",
]);

function isFilled(value) {
  if (Array.isArray(value)) return value.length > 0;
  if (value && typeof value === "object") return true;
  return typeof value === "string" ? value.trim() !== "" : value != null;
}

const STEP_COMPONENTS = [
  PropertyDataStep,
  PropertyAddressStep,
  PropertyContactStep,
  PropertyReviewStep,
];

// Subtítulo da página em cada etapa, como nos frames: as etapas Dados e
// Endereço não têm (PROP 05.01 e 05.05); Contato e Revisão têm (PROP 13.01 e
// 05.52).
const STEP_SUBTITLES = Object.freeze({
  contact: "Informe contato e responsáveis.",
  review: "Confira os dados antes de cadastrar.",
});

/**
 * Formulário em etapas do cadastro de uma propriedade: Dados, Endereço, Contato
 * e Revisão, com o indicador de etapas em barras (PROP 05.01 a 05.11, 05.52,
 * 05.53 e 13.01; DEC-082 q1; SPEC-005, FR-026).
 *
 * A edição não passa por aqui: ela usa `PropertyEditForm`, que reaproveita as
 * mesmas etapas como seções independentes, salvas uma de cada vez.
 *
 * @param {object} [initialValues] valores de partida. Por padrão, os vazios.
 * @param {string | null} [draftUserId] usuário dono do rascunho (SPEC-041). Sem
 *   ele, o formulário não lê nem grava rascunho.
 * @param {(info: { hasDraft: boolean, hasFieldsOutsideDraft: boolean }) => void} [onCancel]
 *   "Cancelar" na primeira etapa. Com rascunho, a tela sai sem perguntar, salvo
 *   quando há campos fora do rascunho preenchidos (DEC-129).
 * @param {(values: object) => Promise<boolean | void>} onSubmit devolve `true`
 *   quando o servidor confirmou o cadastro; só então o rascunho é apagado.
 */
export default function PropertyForm({
  title = "Cadastrar nova propriedade",
  options,
  initialValues = INITIAL_PROPERTY_FORM_VALUES,
  cancelLabel = "Cancelar",
  submitLabel = "Cadastrar propriedade",
  onSubmit,
  onCancel,
  onDirtyChange,
  draftUserId = null,
}) {
  const { width } = useWindowDimensions();
  const draft = useFormDraft({
    formType: DRAFT_FORM_TYPES.PROPERTY,
    userId: draftUserId,
    labelField: "name",
  });
  const hasDraft =
    Boolean(draftUserId) && DRAFT_CONFIG.enabledFormTypes.includes(DRAFT_FORM_TYPES.PROPERTY);
  const isOffline = useIsOffline();
  const [submitFailed, setSubmitFailed] = useState(false);
  const prefersReducedMotion = useReducedMotion();
  const [values, setValues] = useState(initialValues);
  // Os valores mais recentes, para gravar o campo no `onBlur` sem esperar a
  // próxima renderização.
  const valuesRef = useRef(initialValues);
  const [errors, setErrors] = useState({});
  const [currentStep, setCurrentStep] = useState(0);
  const [furthestStep, setFurthestStep] = useState(0);
  const [outgoingStep, setOutgoingStep] = useState(null);
  const [direction, setDirection] = useState("forward");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const [slide] = useState(() => new Animated.Value(1));
  const isSlidingRef = useRef(false);
  const scrollRef = useRef(null);
  // O estado só chega ao botão na próxima renderização; um toque duplo antes
  // disso enviaria o cadastro duas vezes.
  const isSubmittingRef = useRef(false);
  const addressLookup = usePropertyAddressLookup();
  const isAddressBlocked =
    currentStep === ADDRESS_STEP &&
    (addressLookup.isLookingUp || isZipCodeIncomplete(values.zipCode));
  // PROP 13.06: sem conseguir carregar as pessoas e sem ninguém escolhido, a
  // etapa Contato não avança.
  const [areManagersAvailable, setAreManagersAvailable] = useState(true);
  const isManagersBlocked =
    currentStep === CONTACT_STEP && !areManagersAvailable && !(values.managers?.length > 0);
  const isStepBlocked = isAddressBlocked || isManagersBlocked;

  const goToStep = useCallback(
    (nextStep) => {
      if (nextStep === currentStep || isSlidingRef.current) return;

      Keyboard.dismiss();
      // A etapa nova começa do topo, com o título e o "Voltar" à vista, e não
      // na posição em que a anterior estava rolada.
      scrollRef.current?.scrollTo?.({ y: 0, animated: false });
      isSlidingRef.current = true;
      setDirection(nextStep > currentStep ? "forward" : "back");
      setOutgoingStep(currentStep);
      setCurrentStep(nextStep);
      setFurthestStep((furthest) => Math.max(furthest, nextStep));
      slide.setValue(0);

      // Um quadro de folga para a etapa que entra montar antes de animar; sem
      // ele o primeiro quadro já aparece deslocado.
      requestAnimationFrame(() => {
        Animated.timing(slide, {
          toValue: 1,
          duration: prefersReducedMotion ? 0 : SLIDE_DURATION_MS,
          easing: Easing.out(Easing.cubic),
          useNativeDriver: true,
        }).start(({ finished }) => {
          if (finished) setOutgoingStep(null);
          isSlidingRef.current = false;
        });
      });
    },
    [currentStep, prefersReducedMotion, slide],
  );

  /**
   * Aceita `(campo, valor)` ou um objeto com vários campos de uma vez — escolher
   * um responsável, por exemplo, grava identificador e nome juntos, e gravá-los
   * em duas chamadas deixaria um estado intermediário incoerente.
   */
  function updateValue(fieldOrPatch, value) {
    const patch =
      typeof fieldOrPatch === "string"
        ? { [fieldOrPatch]: value }
        : fieldOrPatch;

    setSubmitError("");
    setSubmitFailed(false);
    // O erro de um campo some assim que ele é editado; o resto do formulário
    // mantém os erros que já estavam à vista.
    setErrors((current) => {
      const touched = Object.keys(patch).filter((field) => current[field]);
      if (touched.length === 0) return current;

      const next = { ...current };
      touched.forEach((field) => delete next[field]);
      return next;
    });
    valuesRef.current = { ...valuesRef.current, ...patch };
    setValues((current) => ({ ...current, ...patch }));
    onDirtyChange?.(true);

    // Qualquer campo preenchido com o aviso aberto descarta o rascunho anterior,
    // inclusive os que não entram nele (SPEC-041, FR-006).
    Object.entries(patch).forEach(([field, fieldValue]) => draft.fieldChanged(field, fieldValue));

    // Listas gravam ao escolher; a busca do CEP preenche vários campos de uma
    // vez, e eles gravam ao chegar (SPEC-041, FR-004). O texto digitado grava
    // ao sair do campo (`leaveField`).
    const isPatch = typeof fieldOrPatch !== "string";
    Object.entries(patch).forEach(([field, fieldValue]) => {
      if (!DRAFT_FIELD_SET.has(field)) return;
      if (DRAFT_SELECT_FIELDS.has(field) || (isPatch && field !== "zipCode")) {
        draft.fieldLeft(field, fieldValue);
      }
    });
  }

  /** Grava no rascunho o campo de texto que o colaborador acabou de deixar. */
  function leaveField(field) {
    if (DRAFT_FIELD_SET.has(field)) draft.fieldLeft(field, valuesRef.current[field]);
  }

  async function acceptDraft() {
    const { values: restored } = await draft.accept();
    const next = { ...INITIAL_PROPERTY_FORM_VALUES, ...restored };
    valuesRef.current = next;
    setValues(next);
    setErrors({});
    onDirtyChange?.(true);
    // O rascunho restaurado abre na etapa Dados (PROP 14.03).
    if (currentStep !== 0) goToStep(0);
  }

  function handleCancel() {
    draft.cancel();
    draft.dismissNotice();
    onCancel?.({
      hasDraft,
      hasFieldsOutsideDraft: PROPERTY_FIELDS_OUTSIDE_DRAFT.some((field) =>
        isFilled(valuesRef.current[field]),
      ),
    });
  }

  /** Valida da etapa atual até `targetStep - 1`, parando na primeira inválida. */
  function validateUntil(targetStep) {
    for (let step = currentStep; step < targetStep; step += 1) {
      const stepErrors = validatePropertyFormStep(step, values);

      if (Object.keys(stepErrors).length > 0) {
        setErrors(stepErrors);
        goToStep(step);
        return false;
      }
    }

    setErrors({});
    return true;
  }

  function handleStepPress(step) {
    // Voltar é sempre livre: o que já foi preenchido continua lá.
    if (step <= currentStep) {
      goToStep(step);
      return;
    }

    // Avançar espera a consulta do CEP, como "Próximo" (seção 5.2.1).
    if (isStepBlocked) return;

    if (validateUntil(step)) goToStep(step);
  }

  async function handleSubmit() {
    if (isSubmittingRef.current) return;

    const invalidStep = findFirstInvalidStep(values);

    if (invalidStep !== -1) {
      setErrors(validatePropertyFormStep(invalidStep, values));
      goToStep(invalidStep);
      return;
    }

    Keyboard.dismiss();
    isSubmittingRef.current = true;
    setIsSubmitting(true);
    setSubmitError("");
    setSubmitFailed(false);

    try {
      const confirmed = await onSubmit(values);
      // Só a confirmação do servidor apaga o rascunho (SPEC-014, FR-010).
      if (confirmed === true) await draft.clearAfterSuccess();
    } catch (error) {
      // O serviço aponta o campo recusado (o CNPJ repetido, PROP 02.7); leva o
      // usuário até ele. O resto vira aviso geral.
      const { field, fieldMessage, message } = readSubmitError(error);
      const fieldStep = field ? findStepByField(field) : -1;

      if (fieldStep !== -1) {
        setErrors({ [field]: fieldMessage });
        goToStep(fieldStep);
      } else if (hasDraft) {
        // Envio falhou com rascunho: a faixa do PROP 14.08, com o rascunho
        // mantido.
        setSubmitFailed(true);
      } else {
        setSubmitError(message);
      }
    } finally {
      isSubmittingRef.current = false;
      setIsSubmitting(false);
    }
  }

  function handleNext() {
    if (currentStep === LAST_STEP) {
      handleSubmit();
      return;
    }

    const stepErrors = validatePropertyFormStep(currentStep, values);

    if (Object.keys(stepErrors).length > 0) {
      setErrors(stepErrors);
      return;
    }

    setErrors({});
    goToStep(currentStep + 1);
  }

  // O voltar do Android recua uma etapa antes de sair do cadastro.
  const goBack = useCallback(() => {
    if (currentStep > 0) {
      goToStep(currentStep - 1);
      return;
    }

    handleCancel();
    // `handleCancel` só lê refs e props estáveis do gancho.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentStep, goToStep, onCancel, hasDraft]);

  const handleHardwareBack = useCallback(() => {
    goBack();
    return true;
  }, [goBack]);

  useHardwareBack(handleHardwareBack);

  const incomingTranslateX = slide.interpolate({
    inputRange: [0, 1],
    outputRange: [direction === "forward" ? width : -width, 0],
  });
  const outgoingTranslateX = slide.interpolate({
    inputRange: [0, 1],
    outputRange: [0, direction === "forward" ? -width : width],
  });

  function renderStep(step) {
    const StepComponent = STEP_COMPONENTS[step];

    return (
      <StepComponent
        errors={step === currentStep ? errors : {}}
        notice={step === currentStep ? getFormErrorNotice(errors) : null}
        addressLookup={addressLookup}
        onChange={updateValue}
        onFieldBlur={leaveField}
        onManagersAvailabilityChange={step === CONTACT_STEP ? setAreManagersAvailable : undefined}
        onEditStep={handleStepPress}
        options={options}
        values={values}
      />
    );
  }

  const isLastStep = currentStep === LAST_STEP;
  const nextLabel = isLastStep
    ? submitLabel
    : `Continuar: ${PROPERTY_FORM_STEPS[currentStep + 1].label}`;

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        ref={scrollRef}
        contentContainerStyle={styles.container}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        {/* "Voltar" recua uma etapa; na primeira, sai como "Cancelar". */}
        <PageHeading
          onBack={goBack}
          subtitle={STEP_SUBTITLES[PROPERTY_FORM_STEPS[currentStep].key]}
          title={title}
        />

        {/* Avisos do rascunho acima das etapas (PROP 14.08, 14.09 e 14.10). */}
        {submitFailed ? (
          <InlineAlert
            action={{ label: "Tentar novamente", onPress: handleSubmit }}
            title={SUBMIT_FAILED}
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {draft.notice?.kind === "saveFailed" ? (
          <InlineAlert title={draft.notice.message} tone={ALERT_TONES.WARNING} />
        ) : null}
        {hasDraft && isOffline ? <DraftOfflineBanner /> : null}

        <StepProgress
          currentStep={currentStep}
          estimate={PROPERTY_FORM_ESTIMATE}
          furthestStep={furthestStep}
          onStepPress={handleStepPress}
          steps={PROPERTY_FORM_STEPS}
        />

        {/* Selo "Rascunho salvo" (PROP 14.06) e aviso "Continuar de onde
            parou?" (PROP 14.01), que nunca aparecem juntos (FR-003). */}
        {draft.savedBadgeVisible ? <DraftSavedBadge /> : null}
        {draft.status === "offer" ? (
          <DraftOfferCard
            body={OFFER_BODY.property({
              label: draft.offerLabel,
              savedAt: draft.offerSavedAt,
            })}
            onAccept={acceptDraft}
          />
        ) : null}

        <View style={styles.viewport}>
          {outgoingStep !== null ? (
            <Animated.View
              pointerEvents="none"
              style={[
                styles.outgoingStep,
                { transform: [{ translateX: outgoingTranslateX }] },
              ]}
            >
              {renderStep(outgoingStep)}
            </Animated.View>
          ) : null}

          <Animated.View
            style={{ transform: [{ translateX: incomingTranslateX }] }}
          >
            {renderStep(currentStep)}
          </Animated.View>
        </View>

        {submitError ? <InlineNotice message={submitError} /> : null}
      </KeyboardAwareScrollView>

      {/* Barra de ação fixa enquanto o formulário rola (PROP 05.01 e 05.52):
        "Cancelar" na primeira etapa e "Voltar" nas demais, e "Continuar:
        <próxima etapa>" ou "Cadastrar propriedade", que vira "Cadastrando…"
        durante o envio (PROP 05.53). */}
      <View style={styles.actionBar}>
        <View style={styles.actions}>
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            disabled={isSubmitting}
            label={currentStep === 0 ? cancelLabel : "Voltar"}
            onPress={currentStep === 0 ? handleCancel : goBack}
            size={BUTTON_SIZES.LARGE}
            style={[styles.secondaryAction, isSubmitting && styles.dimmed]}
            textStyle={styles.actionText}
          />
          <Button
            // Seção 5.2.1: avançar espera a consulta do CEP e o CEP completo;
            // na etapa Contato, os responsáveis indisponíveis (PROP 13.06).
            disabled={isStepBlocked}
            iconRight={isLastStep ? undefined : "arrow-right"}
            iconSize={18}
            label={nextLabel}
            loading={isSubmitting}
            loadingLabel="Cadastrando…"
            onPress={handleNext}
            size={BUTTON_SIZES.LARGE}
            style={[styles.primaryAction, isStepBlocked && styles.dimmed]}
            textStyle={styles.actionText}
          />
        </View>
      </View>

      {/* "O rascunho anterior foi descartado." (PROP 14.04), acima da barra. */}
      <Toast
        bottomOffset={96}
        duration={DISCARDED_NOTICE_MS}
        message={draft.notice?.kind === "discarded" ? draft.notice.message : null}
        onHide={draft.dismissNotice}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  container: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    paddingBottom: 20,
    gap: 16,
  },
  // A margem negativa devolve à sombra do card o espaço que o recorte da
  // transição tiraria dela.
  viewport: {
    position: "relative",
    marginHorizontal: -8,
    paddingHorizontal: 8,
    overflow: "hidden",
  },
  outgoingStep: {
    position: "absolute",
    top: 0,
    right: 8,
    left: 8,
  },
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
  actions: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  secondaryAction: { alignSelf: "auto", paddingHorizontal: 16 },
  primaryAction: { flex: 1, alignSelf: "auto", borderRadius: 12 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16 },
  dimmed: { opacity: 0.5 },
});
