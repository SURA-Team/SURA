import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Stepper from "@/components/ui/Stepper";
import PropertyAddressStep from "@/features/properties/components/PropertyAddressStep";
import PropertyContactStep from "@/features/properties/components/PropertyContactStep";
import PropertyDataStep from "@/features/properties/components/PropertyDataStep";
import PropertyPhotoStep from "@/features/properties/components/PropertyPhotoStep";
import {
  findFirstInvalidStep,
  findStepByField,
  INITIAL_PROPERTY_FORM_VALUES,
  PROPERTY_FORM_STEPS,
  validatePropertyFormStep,
} from "@/features/properties/property-form-model";
import useHardwareBack from "@/hooks/useHardwareBack";
import useReducedMotion from "@/hooks/useReducedMotion";
import { ApiRequestError } from "@/services/http/errors";
import { colors, fontVariants, typography } from "@/theme";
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

const STEP_COMPONENTS = [
  PropertyDataStep,
  PropertyAddressStep,
  PropertyContactStep,
  PropertyPhotoStep,
];

function getSubmitErrorMessage(error, fallbackMessage) {
  if (!(error instanceof ApiRequestError)) return fallbackMessage;

  // 400, 403, 404 e 409 são recusas de negócio: a mensagem do serviço já diz o
  // que está errado, o que não é permitido ou o que não existe mais.
  if ([400, 403, 404, 409].includes(error.status)) return error.message;

  if (error.status === 0) {
    return "Não foi possível conectar. Verifique sua internet e tente novamente.";
  }

  return fallbackMessage;
}

/**
 * Formulário em etapas de uma propriedade, usado pelo cadastro e pela edição.
 *
 * A diferença entre os dois é só o que entra e o que sai: `initialValues` traz o
 * que já está gravado e os rótulos dizem o que o botão faz. As etapas, a
 * validação e o tratamento de erro são os mesmos.
 *
 * @param {object} [initialValues] valores de partida. No cadastro, os vazios.
 * @param {boolean} [cancelReturnsToPreviousStep] faz o botão secundário recuar
 *   uma etapa antes de sair do formulário, como o voltar do Android. Usado pela
 *   edição, onde ele se chama "Voltar".
 * @param {boolean} [isEditing] repassado às etapas. Só a da foto usa: editar
 *   parte de uma imagem que já existe, cadastrar parte do nada.
 */
export default function PropertyForm({
  options,
  initialValues = INITIAL_PROPERTY_FORM_VALUES,
  isEditing = false,
  cancelLabel = "Cancelar",
  cancelReturnsToPreviousStep = false,
  submitLabel = "Concluir",
  submitErrorFallback = "Não foi possível cadastrar a propriedade. Tente novamente em alguns instantes.",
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

  const goToStep = useCallback(
    (nextStep) => {
      if (nextStep === currentStep || isSlidingRef.current) return;

      Keyboard.dismiss();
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

    if (validateUntil(step)) goToStep(step);
  }

  async function handleSubmit() {
    const invalidStep = findFirstInvalidStep(values);

    if (invalidStep !== -1) {
      setErrors(validatePropertyFormStep(invalidStep, values));
      goToStep(invalidStep);
      return;
    }

    Keyboard.dismiss();
    setIsSubmitting(true);
    setSubmitError("");

    try {
      await onSubmit(values);
    } catch (error) {
      setSubmitError(getSubmitErrorMessage(error, submitErrorFallback));

      // O serviço aponta o campo recusado; leva o usuário até ele.
      const field = error?.details?.field;
      const fieldStep = field ? findStepByField(field) : -1;

      if (fieldStep !== -1) {
        setErrors({ [field]: error.message });
        goToStep(fieldStep);
      }
    } finally {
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
        errors={errors}
        isEditing={isEditing}
        onChange={updateValue}
        options={options}
        values={values}
      />
    );
  }

  return (
    <View style={styles.container}>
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

      {submitError ? (
        <Text accessibilityLiveRegion="polite" style={styles.submitError}>
          {submitError}
        </Text>
      ) : null}

      <View style={styles.actions}>
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          disabled={isSubmitting}
          label={cancelLabel}
          onPress={cancelReturnsToPreviousStep ? goBack : onCancel}
          size={BUTTON_SIZES.LARGE}
          style={styles.actionButton}
        />
        <Button
          label={currentStep === LAST_STEP ? submitLabel : "Próximo"}
          loading={isSubmitting}
          onPress={handleNext}
          size={BUTTON_SIZES.LARGE}
          style={styles.actionButton}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16, paddingBottom: 20 },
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
  submitError: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
    textAlign: "center",
  },
  actions: {
    flexDirection: "row",
    gap: 12,
  },
  actionButton: {
    flex: 1,
    borderRadius: 8,
  },
});
