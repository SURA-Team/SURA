import * as ImagePicker from "expo-image-picker";
import { router } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { Platform, StyleSheet, View } from "react-native";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import Stepper from "@/components/ui/Stepper";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import FirstAccessLayout from "@/features/first-access/components/FirstAccessLayout";
import RegistrationAddressStep, {
  LOOKUP_STATE,
} from "@/features/first-access/components/RegistrationAddressStep";
import RegistrationDataStep from "@/features/first-access/components/RegistrationDataStep";
import RegistrationDone from "@/features/first-access/components/RegistrationDone";
import RegistrationPhotoStep, {
  PHOTO_STATE,
} from "@/features/first-access/components/RegistrationPhotoStep";
import RegistrationReview from "@/features/first-access/components/RegistrationReview";
import {
  EMPTY_REGISTRATION,
  MESSAGES,
  PHOTO_MAX_BYTES,
  REGISTRATION_FEEDBACK,
  REGISTRATION_STEPS,
  STEP,
  getRegistrationErrorFeedback,
  isPostalCodeComplete,
  joinCityState,
  toRegistrationInput,
  validateAddressStep,
  validateDataStep,
} from "@/features/first-access/registration-form-model";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { ACCESS_STAGE } from "@/services/auth/access-stage";
import {
  completeMyRegistration,
  lookupAddressByPostalCode,
  uploadProfilePhoto,
} from "@/services/users/users-service";

const STEP_DESCRIPTIONS = Object.freeze({
  [STEP.DATA]: "Preencha seus dados pessoais.",
  [STEP.ADDRESS]: "Digite o CEP e completamos o endereço.",
  [STEP.PHOTO]: "Adicione uma foto para a equipe te reconhecer.",
  [STEP.REVIEW]: "Confira seus dados antes de criar a conta.",
});

const ADDRESS_FROM_LOOKUP = Object.freeze(["street", "district", "cityState"]);

/**
 * Autocadastro do primeiro acesso (FEAT-USER-013, seção 8 da Especificação de
 * UX/UI — Usuários). Enquanto não termina, é a única tela disponível; se o app
 * fechar no meio, o próximo acesso volta para cá.
 */
export default function RegistrationScreen() {
  const { accessStage, finishRegistration, signOut, user } = useAuth();
  const [step, setStep] = useState(STEP.DATA);
  const [furthestStep, setFurthestStep] = useState(STEP.DATA);
  const [values, setValues] = useState(EMPTY_REGISTRATION);
  const [errors, setErrors] = useState({});
  const [cpfInUse, setCpfInUse] = useState(false);
  const [lookupState, setLookupState] = useState(LOOKUP_STATE.IDLE);
  // Campos que a consulta do CEP preencheu: só eles ficam travados.
  const [lockedAddressFields, setLockedAddressFields] = useState([]);
  const [photo, setPhoto] = useState(null);
  const [photoState, setPhotoState] = useState(PHOTO_STATE.EMPTY);
  const [photoFileId, setPhotoFileId] = useState(null);
  const [photoPermissionDenied, setPhotoPermissionDenied] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitFailed, setSubmitFailed] = useState(false);
  const [isDone, setIsDone] = useState(false);
  // Só a consulta mais recente do CEP vale: digitar de novo descarta a anterior.
  const lookupIdRef = useRef(0);
  const context = { userId: user?.id, email: user?.email };

  // Concluído o cadastro, o acesso é liberado e a rota protegida da home passa
  // a existir: só então dá para navegar até ela.
  useEffect(() => {
    if (isDone && accessStage === ACCESS_STAGE.READY) router.replace("/home");
  }, [accessStage, isDone]);

  // PENDENTE na spec: o "Voltar" da etapa Dados e o destino de "Já tenho
  // conta — Entrar". Os dois encerram a sessão e voltam ao login.
  const leaveToLogin = useCallback(async () => {
    await signOut();
    router.replace("/");
  }, [signOut]);

  const goBack = useCallback(() => {
    if (isSubmitting) return;
    if (step === STEP.DATA) leaveToLogin();
    else setStep((current) => current - 1);
  }, [isSubmitting, leaveToLogin, step]);

  useHardwareBack(
    useCallback(() => {
      if (!isDone) goBack();
      return true;
    }, [goBack, isDone]),
  );

  function goTo(nextStep) {
    setStep(nextStep);
    setFurthestStep((current) => Math.max(current, nextStep));
  }

  function clearError(field) {
    setErrors((current) => {
      if (!current[field]) return current;
      const { [field]: _removed, ...rest } = current;
      return rest;
    });
  }

  async function lookUpPostalCode(postalCode) {
    const lookupId = ++lookupIdRef.current;
    setLookupState(LOOKUP_STATE.LOADING);

    try {
      const address = await lookupAddressByPostalCode(postalCode);
      if (lookupId !== lookupIdRef.current) return;

      const found = {
        street: address.street ?? "",
        district: address.district ?? "",
        cityState: joinCityState(address),
      };
      const filled = ADDRESS_FROM_LOOKUP.filter((key) => found[key].trim());

      setValues((current) => ({ ...current, ...found }));
      setErrors((current) =>
        Object.fromEntries(Object.entries(current).filter(([key]) => !filled.includes(key))),
      );
      setLockedAddressFields(filled);
      setLookupState(LOOKUP_STATE.FOUND);
    } catch (error) {
      if (lookupId !== lookupIdRef.current) return;

      if (error?.code === "VALIDATION_ERROR") {
        setLookupState(LOOKUP_STATE.IDLE);
        setErrors((current) => ({ ...current, postalCode: MESSAGES.POSTAL_CODE_INVALID }));
        return;
      }

      // `ADDRESS_NOT_FOUND`, ViaCEP indisponível ou falha de conexão: o
      // preenchimento manual fica livre, sem bloquear (ADR-027).
      setLookupState(LOOKUP_STATE.NOT_FOUND);
    }
  }

  function handleChange(field, value) {
    clearError(field);
    if (field === "cpf") setCpfInUse(false);

    if (field !== "postalCode") {
      setValues((current) => ({ ...current, [field]: value }));
      return;
    }

    // Corrigir o CEP refaz a consulta e limpa o que ela tinha preenchido.
    lookupIdRef.current += 1;
    setLookupState(LOOKUP_STATE.IDLE);
    setLockedAddressFields([]);
    setValues((current) => ({
      ...current,
      postalCode: value,
      ...Object.fromEntries(lockedAddressFields.map((key) => [key, ""])),
    }));

    if (isPostalCodeComplete(value)) lookUpPostalCode(value);
  }

  function continueFrom(currentStep) {
    const validate = currentStep === STEP.DATA ? validateDataStep : validateAddressStep;
    const nextErrors = validate(values);

    setErrors(nextErrors);
    if (Object.keys(nextErrors).length === 0) goTo(currentStep + 1);
  }

  async function pickPhoto() {
    setPhotoPermissionDenied(false);
    try {
      if (Platform.OS !== "web") {
        const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
        // A foto atual, se houver, continua; só o aviso aparece.
        if (!permission.granted) {
          setPhotoPermissionDenied(true);
          return;
        }
      }

      const result = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ["images"],
        allowsEditing: true,
        aspect: [1, 1],
        quality: 0.8,
      });
      if (result.canceled) return;

      const [asset] = result.assets ?? [];
      if (!asset) return;

      const file = {
        uri: asset.uri,
        fileName: asset.fileName ?? null,
        fileSize: asset.fileSize ?? null,
        mimeType: asset.mimeType ?? null,
      };

      if (file.fileSize && file.fileSize > PHOTO_MAX_BYTES) {
        setPhoto(null);
        setPhotoFileId(null);
        setPhotoState(PHOTO_STATE.TOO_LARGE);
        return;
      }

      setPhoto(file);
      setPhotoFileId(null);
      setPhotoState(PHOTO_STATE.UPLOADING);

      // A foto vai ao serviço antes de concluir; o cadastro leva só a
      // referência (ADR-015).
      const uploaded = await uploadProfilePhoto(file);
      setPhotoFileId(uploaded.fileId);
      setPhotoState(uploaded.verification === "rejected" ? PHOTO_STATE.REJECTED : PHOTO_STATE.VERIFYING);
    } catch {
      setPhotoState(PHOTO_STATE.UPLOAD_FAILED);
    }
  }

  function removePhoto() {
    setPhotoPermissionDenied(false);
    setPhoto(null);
    setPhotoFileId(null);
    setPhotoState(PHOTO_STATE.EMPTY);
  }

  function skipPhoto() {
    removePhoto();
    goTo(STEP.REVIEW);
  }

  async function submit() {
    if (isSubmitting) return;

    setIsSubmitting(true);
    setSubmitFailed(false);
    try {
      // A foto recusada não é gravada; o cadastro segue sem ela (FEAT-USER-013).
      const fileId = photoState === PHOTO_STATE.VERIFYING ? photoFileId : null;
      await completeMyRegistration(toRegistrationInput(values, fileId), context);
      setIsDone(true);
    } catch (error) {
      const feedback = getRegistrationErrorFeedback(error);

      if (feedback.type === REGISTRATION_FEEDBACK.FIELD) {
        setErrors({ [feedback.field]: feedback.message });
        setCpfInUse(Boolean(feedback.showSignInLink));
        setStep(feedback.step);
      } else if (feedback.type === REGISTRATION_FEEDBACK.ALREADY_ACTIVE) {
        setIsDone(true);
        finishRegistration();
      } else {
        // Os dados ficam mantidos e o botão passa a "Tentar novamente".
        setSubmitFailed(true);
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isDone) {
    return (
      <FirstAccessLayout scrollKey="done">
        <RegistrationDone onGoHome={finishRegistration} />
      </FirstAccessLayout>
    );
  }

  const initials = [values.firstName, values.lastName]
    .map((part) => part.trim()[0] ?? "")
    .join("")
    .toUpperCase();

  return (
    <FirstAccessLayout backDisabled={isSubmitting} onBack={goBack} scrollKey={String(step)}>
      <View style={styles.container}>
        <AuthScreenHeader
          description={STEP_DESCRIPTIONS[step]}
          eyebrow="Crie seu acesso"
          title="Crie sua conta"
        />

        <Stepper
          currentStep={step}
          furthestStep={furthestStep}
          onStepPress={(index) => {
            if (!isSubmitting && index <= furthestStep) setStep(index);
          }}
          steps={REGISTRATION_STEPS}
          style={styles.stepper}
        />

        {step === STEP.DATA ? (
          <>
            <RegistrationDataStep
              cpfInUse={cpfInUse}
              errors={errors}
              onChange={handleChange}
              onSignIn={leaveToLogin}
              values={values}
            />
            <Button
              label="Continuar"
              onPress={() => continueFrom(STEP.DATA)}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
            />
          </>
        ) : null}

        {step === STEP.ADDRESS ? (
          <>
            <RegistrationAddressStep
              errors={errors}
              lockedFields={lockedAddressFields}
              lookupState={lookupState}
              onChange={handleChange}
              values={values}
            />
            <Button
              disabled={lookupState === LOOKUP_STATE.LOADING}
              label="Continuar"
              onPress={() => continueFrom(STEP.ADDRESS)}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
            />
          </>
        ) : null}

        {step === STEP.PHOTO ? (
          <RegistrationPhotoStep
            errorMessage={
              photoPermissionDenied
                ? MESSAGES.PHOTO_PERMISSION_DENIED
                : photoState === PHOTO_STATE.TOO_LARGE
                  ? MESSAGES.PHOTO_TOO_LARGE
                  : null
            }
            onContinue={() => goTo(STEP.REVIEW)}
            onPick={pickPhoto}
            onRemove={removePhoto}
            onSkip={skipPhoto}
            photo={photo}
            photoState={photoState}
          />
        ) : null}

        {step === STEP.REVIEW ? (
          <>
            {submitFailed ? (
              <InlineAlert
                description="Verifique sua conexão e tente novamente. Seus dados foram mantidos."
                title="Não foi possível criar sua conta"
                tone={ALERT_TONES.DANGER}
              />
            ) : null}
            <RegistrationReview
              disabled={isSubmitting}
              email={user?.email}
              initials={initials}
              onEdit={(index) => setStep(index)}
              photo={photoState === PHOTO_STATE.VERIFYING ? photo : null}
              values={values}
            />
            <Button
              accessibilityState={{ busy: isSubmitting, disabled: isSubmitting }}
              disabled={isSubmitting}
              label={isSubmitting ? "Criando conta…" : submitFailed ? "Tentar novamente" : "Criar conta"}
              onPress={submit}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
            />
          </>
        ) : null}
      </View>
    </FirstAccessLayout>
  );
}

const styles = StyleSheet.create({
  container: { gap: 20 },
  stepper: { marginTop: -12 },
  button: { borderRadius: 14 },
});
