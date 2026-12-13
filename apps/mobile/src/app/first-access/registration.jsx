import * as ImagePicker from "expo-image-picker";
import { router } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { Platform, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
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
  getPhotoNextAction,
} from "@/features/first-access/components/RegistrationPhotoStep";
import RegistrationReview from "@/features/first-access/components/RegistrationReview";
import {
  EMPTY_REGISTRATION,
  MESSAGES,
  NEXT_LABELS,
  PHOTO_MAX_BYTES,
  REGISTRATION_FEEDBACK,
  REGISTRATION_STEPS,
  STEP,
  STEP_FIELDS,
  STEP_HEADINGS,
  formatRegistrationProgress,
  getRegistrationErrorFeedback,
  isPostalCodeComplete,
  toRegistrationInput,
  validateAddressStep,
  validateDataStep,
} from "@/features/first-access/registration-form-model";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { colors, fontVariants } from "@/theme";
import { ACCESS_STAGE } from "@/services/auth/access-stage";
import { isAcceptedImageContentType } from "@/services/files/file-rules";
import { onlyDigits } from "@/services/users/user-input";
import {
  completeMyRegistration,
  lookupAddressByPostalCode,
  uploadProfilePhoto,
} from "@/services/users/users-service";

const ADDRESS_FROM_LOOKUP = Object.freeze(["state", "city", "street", "district"]);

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
  // Aviso "A conta não foi criada" (USR 17.06): recusa do servidor com campos
  // em mais de uma etapa.
  const [showRejectedNotice, setShowRejectedNotice] = useState(false);
  // Aviso do limite de recusas por CPF em uso (USR 17.22, FR-015). Os botões
  // seguem disponíveis: um novo envio repete a recusa enquanto o servidor a
  // mantiver.
  const [cpfAttemptsExceeded, setCpfAttemptsExceeded] = useState(false);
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

  // "Cancelar" na etapa Dados: encerra a sessão e volta ao login, sem guardar o
  // que foi preenchido (FR-017; DEC-084 q2 e DEC-074 q4).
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
        state: address.state ?? "",
        city: address.city ?? "",
        street: address.street ?? "",
        district: address.district ?? "",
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

      // Nos dois casos, o preenchimento manual fica livre, sem bloquear
      // (ADR-027): `ADDRESS_NOT_FOUND`, que cobre também o ViaCEP sem resposta,
      // é o USR 17.09; o próprio Serviço de Usuários sem resposta (rede, 5xx,
      // tempo esgotado) é o USR 17.10 (D7 do plano).
      setLookupState(
        error?.code === "ADDRESS_NOT_FOUND" ? LOOKUP_STATE.NOT_FOUND : LOOKUP_STATE.UNAVAILABLE,
      );
    }
  }

  function handleChange(field, value) {
    clearError(field);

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

  // CEP começado e incompleto: sem consulta, "Confira o CEP: são 8 números." ao
  // sair do campo e "Continuar" desabilitado (USR 17.11; seção 8.1).
  const postalCodeInvalid =
    onlyDigits(values.postalCode).length > 0 && !isPostalCodeComplete(values.postalCode);

  function handlePostalCodeBlur() {
    if (postalCodeInvalid) {
      setErrors((current) => ({ ...current, postalCode: MESSAGES.POSTAL_CODE_INVALID }));
    }
  }

  function continueFrom(currentStep) {
    const validate = currentStep === STEP.DATA ? validateDataStep : validateAddressStep;
    const nextErrors = validate(values);

    // Os erros das outras etapas, vindos da recusa do servidor, continuam
    // marcados até a pessoa chegar a eles (USR 17.06).
    setErrors((current) => ({
      ...Object.fromEntries(
        Object.entries(current).filter(([field]) => !STEP_FIELDS[currentStep].includes(field)),
      ),
      ...nextErrors,
    }));
    setShowRejectedNotice(false);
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

      // Só a resposta rápida do ADR-015 (tamanho e tipo); o servidor valida de novo.
      if (file.fileSize && file.fileSize > PHOTO_MAX_BYTES) {
        setPhoto(null);
        setPhotoFileId(null);
        setPhotoState(PHOTO_STATE.TOO_LARGE);
        return;
      }
      // Sem o tipo informado pelo seletor, quem decide é o envio, pelo conteúdo lido.
      if (file.mimeType && !isAcceptedImageContentType(file.mimeType)) {
        setPhoto(null);
        setPhotoFileId(null);
        setPhotoState(PHOTO_STATE.UNSUPPORTED_TYPE);
        return;
      }

      setPhoto(file);
      setPhotoFileId(null);
      setPhotoState(PHOTO_STATE.UPLOADING);

      // A foto vai ao serviço antes de concluir; o cadastro leva só a
      // referência (ADR-015). Enquanto a pessoa está na etapa Perfil, a foto
      // segue "em verificação" (USR 17.15): a recusa só aparece no envio (D2).
      const uploaded = await uploadProfilePhoto(file);
      setPhotoFileId(uploaded.fileId);
      setPhotoState(PHOTO_STATE.VERIFYING);
    } catch (error) {
      // O tipo lido do conteúdo fora do ADR-015 não é falha de conexão (T058).
      const unsupported =
        error?.code === "VALIDATION_ERROR" && error?.details?.field === "contentType";
      if (unsupported) setPhoto(null);
      setPhotoState(unsupported ? PHOTO_STATE.UNSUPPORTED_TYPE : PHOTO_STATE.UPLOAD_FAILED);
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
    setCpfAttemptsExceeded(false);
    try {
      // A foto recusada não é gravada; o cadastro segue sem ela (FEAT-USER-013).
      const fileId = photoState === PHOTO_STATE.VERIFYING ? photoFileId : null;
      await completeMyRegistration(toRegistrationInput(values, fileId), context);
      setIsDone(true);
    } catch (error) {
      const feedback = getRegistrationErrorFeedback(error);

      if (feedback.type === REGISTRATION_FEEDBACK.FIELD) {
        if (feedback.photoRejected) {
          // Foto reprovada na verificação: "Escolher outra foto" ou "Continuar
          // sem foto" na etapa Perfil (USR 17.16, D2 do plano).
          setPhotoFileId(null);
          setPhotoState(PHOTO_STATE.REJECTED);
        }
        setErrors(feedback.errors);
        setShowRejectedNotice(feedback.showNotice);
        setStep(feedback.step);
      } else if (feedback.type === REGISTRATION_FEEDBACK.CPF_ATTEMPTS) {
        setShowRejectedNotice(false);
        setCpfAttemptsExceeded(true);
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
      <FirstAccessLayout
        footer={
          <Button
            label="Ir para o início"
            onPress={finishRegistration}
            size={BUTTON_SIZES.LARGE}
            style={styles.primaryAction}
          />
        }
        scrollKey="done"
      >
        <RegistrationDone />
      </FirstAccessLayout>
    );
  }

  const initials = [values.firstName, values.lastName]
    .map((part) => part.trim()[0] ?? "")
    .join("")
    .toUpperCase();
  const heading = STEP_HEADINGS[step];
  const nextAction = getNextAction();

  // Botão principal da barra fixa de cada etapa (USR 17.01, 17.08, 17.12 a
  // 17.19).
  function getNextAction() {
    if (step === STEP.DATA) {
      return { label: NEXT_LABELS[STEP.DATA], onPress: () => continueFrom(STEP.DATA) };
    }
    if (step === STEP.ADDRESS) {
      return {
        label: NEXT_LABELS[STEP.ADDRESS],
        disabled: lookupState === LOOKUP_STATE.LOADING || postalCodeInvalid,
        onPress: () => continueFrom(STEP.ADDRESS),
      };
    }
    if (step === STEP.PHOTO) {
      const action = getPhotoNextAction(photoState);
      // Com a foto recusada, "Continuar sem foto" segue sem ela (USR 17.16).
      const onPress = photoState === PHOTO_STATE.REJECTED ? skipPhoto : () => goTo(STEP.REVIEW);
      return { ...action, onPress };
    }
    return {
      label: isSubmitting ? "Criando conta…" : submitFailed ? "Tentar novamente" : NEXT_LABELS[STEP.REVIEW],
      disabled: isSubmitting,
      busy: isSubmitting,
      onPress: submit,
    };
  }

  const footer = (
    <>
      <Button
        buttonStyle={BUTTON_STYLES.CLEAR}
        disabled={isSubmitting}
        label={step === STEP.DATA ? "Cancelar" : "Voltar"}
        onPress={step === STEP.DATA ? leaveToLogin : goBack}
        size={BUTTON_SIZES.LARGE}
        style={[styles.secondaryAction, isSubmitting && styles.dimmed]}
      />
      <Button
        accessibilityState={{ busy: Boolean(nextAction.busy), disabled: Boolean(nextAction.disabled) }}
        disabled={nextAction.disabled}
        label={nextAction.label}
        onPress={nextAction.onPress}
        size={BUTTON_SIZES.LARGE}
        style={styles.primaryAction}
      />
    </>
  );

  return (
    <FirstAccessLayout
      backDisabled={isSubmitting}
      footer={footer}
      // A etapa Dados não tem "← Voltar" no topo: a saída é o "Cancelar".
      onBack={step === STEP.DATA ? undefined : goBack}
      scrollKey={String(step)}
    >
      <View style={styles.container}>
        <AuthScreenHeader description={heading.description} eyebrow="Crie sua conta" title={heading.title} />

        <View style={styles.progress}>
          <Text style={styles.progressText}>{formatRegistrationProgress(step)}</Text>
          <Stepper
            currentStep={step}
            furthestStep={furthestStep}
            onStepPress={(index) => {
              if (!isSubmitting && index <= furthestStep) setStep(index);
            }}
            steps={REGISTRATION_STEPS}
          />
        </View>

        {showRejectedNotice ? (
          <InlineAlert
            description={MESSAGES.REJECTED_DESCRIPTION}
            title={MESSAGES.REJECTED_TITLE}
            tone={ALERT_TONES.DANGER}
          />
        ) : null}

        {step === STEP.DATA && cpfAttemptsExceeded ? (
          <InlineAlert
            description={MESSAGES.CPF_ATTEMPTS_DESCRIPTION}
            title={MESSAGES.CPF_ATTEMPTS_TITLE}
            tone={ALERT_TONES.DANGER}
          />
        ) : null}

        {step === STEP.DATA ? (
          <RegistrationDataStep errors={errors} onChange={handleChange} values={values} />
        ) : null}

        {step === STEP.ADDRESS ? (
          <RegistrationAddressStep
            errors={errors}
            lockedFields={lockedAddressFields}
            lookupState={lookupState}
            onChange={handleChange}
            onPostalCodeBlur={handlePostalCodeBlur}
            postalCodeInvalid={postalCodeInvalid}
            values={values}
          />
        ) : null}

        {step === STEP.PHOTO ? (
          <RegistrationPhotoStep
            errorMessage={
              photoPermissionDenied
                ? MESSAGES.PHOTO_PERMISSION_DENIED
                : photoState === PHOTO_STATE.TOO_LARGE
                  ? MESSAGES.PHOTO_TOO_LARGE
                  : photoState === PHOTO_STATE.UNSUPPORTED_TYPE
                    ? MESSAGES.PHOTO_UNSUPPORTED_TYPE
                    : null
            }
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
                description={MESSAGES.SUBMIT_FAILED_DESCRIPTION}
                title={MESSAGES.SUBMIT_FAILED_TITLE}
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
          </>
        ) : null}
      </View>
    </FirstAccessLayout>
  );
}

const styles = StyleSheet.create({
  container: { gap: 20 },
  progress: { marginTop: -12, gap: 8 },
  // "Etapa X de 4 · cerca de 3 min", como no cadastro de propriedade.
  progressText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    color: colors.brand.deep,
  },
  secondaryAction: { alignSelf: "auto", paddingHorizontal: 16 },
  primaryAction: { flex: 1, alignSelf: "auto", borderRadius: 12 },
  dimmed: { opacity: 0.5 },
});
