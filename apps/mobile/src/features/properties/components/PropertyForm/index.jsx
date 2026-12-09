import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineNotice from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import Stepper from "@/components/ui/Stepper";
import PropertyAddressStep from "@/features/properties/components/PropertyAddressStep";
import PropertyContactStep from "@/features/properties/components/PropertyContactStep";
import PropertyDataStep from "@/features/properties/components/PropertyDataStep";
import PropertyPhotoStep from "@/features/properties/components/PropertyPhotoStep";
import {
  findFirstInvalidStep,
  findStepByField,
  formatStepProgress,
  getFormErrorNotice,
  INITIAL_PROPERTY_FORM_VALUES,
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
  Text,
  useWindowDimensions,
  View,
} from "react-native";

const SLIDE_DURATION_MS = 320;
const LAST_STEP = PROPERTY_FORM_STEPS.length - 1;
const ADDRESS_STEP = PROPERTY_FORM_STEPS.findIndex((step) => step.key === "address");
const CONTACT_STEP = PROPERTY_FORM_STEPS.findIndex((step) => step.key === "contact");

const STEP_COMPONENTS = [
  PropertyDataStep,
  PropertyAddressStep,
  PropertyContactStep,
  PropertyPhotoStep,
];

/**
 * Formulário em etapas do cadastro de uma propriedade.
 *
 * A edição não passa por aqui: ela usa `PropertyEditForm`, que reaproveita as
 * mesmas etapas como seções independentes, salvas uma de cada vez.
 *
 * @param {object} [initialValues] valores de partida. Por padrão, os vazios.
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
}) {
  const { width } = useWindowDimensions();
  const prefersReducedMotion = useReducedMotion();
  const [values, setValues] = useState(initialValues);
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
    // O erro de um campo some assim que ele é editado; o resto do formulário
    // mantém os erros que já estavam à vista.
    setErrors((current) => {
      const touched = Object.keys(patch).filter((field) => current[field]);
      if (touched.length === 0) return current;

      const next = { ...current };
      touched.forEach((field) => delete next[field]);
      return next;
    });
    setValues((current) => ({ ...current, ...patch }));
    onDirtyChange?.(true);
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

    try {
      await onSubmit(values);
    } catch (error) {
      // O serviço aponta o campo recusado (o CNPJ repetido, PROP 02.7); leva o
      // usuário até ele. O resto vira aviso geral.
      const { field, fieldMessage, message } = readSubmitError(error);
      const fieldStep = field ? findStepByField(field) : -1;

      if (fieldStep !== -1) {
        setErrors({ [field]: fieldMessage });
        goToStep(fieldStep);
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

    onCancel?.();
  }, [currentStep, goToStep, onCancel]);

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
        onManagersAvailabilityChange={step === CONTACT_STEP ? setAreManagersAvailable : undefined}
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
        <PageHeading onBack={goBack} title={title} />
        <Text style={styles.progress}>{formatStepProgress(currentStep)}</Text>
        <Stepper
          currentStep={currentStep}
          furthestStep={furthestStep}
          onStepPress={handleStepPress}
          steps={PROPERTY_FORM_STEPS}
        />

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

      {/* Barra de ação fixa enquanto o formulário rola (PROP 02.1 a 02.4,
        TASK-ORG-030): "Cancelar" na primeira etapa e "Voltar" nas demais, e
        "Continuar: <próxima etapa>" ou "Cadastrar propriedade". */}
      <View style={styles.actionBar}>
        <View style={styles.actions}>
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            disabled={isSubmitting}
            label={currentStep === 0 ? cancelLabel : "Voltar"}
            onPress={currentStep === 0 ? onCancel : goBack}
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
    </View>
  );
}

const styles = StyleSheet.create({
  // "Etapa X de 4 · cerca de 2 min" (PROP 02.1).
  progress: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    color: colors.brand.deep,
  },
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
