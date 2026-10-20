import * as ImagePicker from "expo-image-picker";
import { useCallback, useRef, useState } from "react";
import { Platform, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Stepper from "@/components/ui/Stepper";
import FileDetailsStep from "@/features/files/components/FileDetailsStep";
import FileReviewStep from "@/features/files/components/FileReviewStep";
import FileSelectStep from "@/features/files/components/FileSelectStep";
import FileUploadResult from "@/features/files/components/FileUploadResult";
import {
  FILE_NAME_ERROR,
  MISSING_FILE_ERROR,
  UPLOAD_STEP,
  UPLOAD_STEPS,
  describeSendError,
  toSelectedFile,
  validateFileName,
  validateSelectedFile,
} from "@/features/files/file-upload-model";
import useFileVerification from "@/features/files/useFileVerification";
import useHardwareBack from "@/hooks/useHardwareBack";
import { sendFile } from "@/services/files/files-service";
import { colors, fontVariants, typography } from "@/theme";

const LIBRARY_PERMISSION_MESSAGE =
  "Permita o acesso às fotos nas configurações do aparelho para escolher o arquivo.";

/**
 * Envio de arquivo com detalhes (FEAT-ARQ-001): etapas Arquivo, Detalhes e
 * Revisão, envio em duas etapas (ADR-015) e acompanhamento da verificação até a
 * liberação ou a recusa (ADR-023). Reutilizável por outras telas.
 *
 * @param {object} context contexto do usuário para o Serviço de Arquivos.
 * @param {() => void} onExit sai do envio ("Voltar", "Cancelar" e descarte).
 * @param {() => void} [onViewFiles] ação "Ver arquivos" do resultado.
 * @param {(result: { fileId: string, status: string }) => void} [onSent]
 *   chamado quando o conteúdo chega ao armazenamento, ainda em verificação.
 */
export default function FileUploadFlow({
  context,
  onExit,
  onViewFiles,
  onSent,
  title = "Enviar arquivo",
}) {
  const [step, setStep] = useState(UPLOAD_STEP.FILE);
  const [file, setFile] = useState(null);
  const [rejection, setRejection] = useState(null);
  const [fileError, setFileError] = useState(null);
  const [name, setName] = useState("");
  const [nameError, setNameError] = useState(null);
  const [stepError, setStepError] = useState(null);
  const [isSending, setIsSending] = useState(false);
  const [sendFailed, setSendFailed] = useState(false);
  const [sent, setSent] = useState(null);
  const [modal, setModal] = useState(null);
  const isPickingRef = useRef(false);
  const status = useFileVerification(sent?.fileId, context);

  const hasDraft = Boolean(file) || Boolean(name.trim());

  function reset() {
    setStep(UPLOAD_STEP.FILE);
    setFile(null);
    setRejection(null);
    setFileError(null);
    setName("");
    setNameError(null);
    setStepError(null);
    setSendFailed(false);
    setSent(null);
  }

  const requestExit = useCallback(() => {
    // Só confirma o descarte quando há algo a perder (ARQ 02.4).
    if (hasDraft && !sent) setModal("discard");
    else onExit();
  }, [hasDraft, onExit, sent]);

  useHardwareBack(
    useCallback(() => {
      if (isSending) return true;
      if (!sent && step > UPLOAD_STEP.FILE) setStep(step - 1);
      else requestExit();
      return true;
    }, [isSending, requestExit, sent, step]),
  );

  async function handlePick() {
    if (isPickingRef.current) return;
    isPickingRef.current = true;

    try {
      if (Platform.OS !== "web") {
        const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
        if (!permission.granted) {
          setFileError(LIBRARY_PERMISSION_MESSAGE);
          return;
        }
      }

      const result = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ["images"],
        quality: 1,
      });
      if (result.canceled || !result.assets?.[0]) return;

      const selected = toSelectedFile(result.assets[0]);
      const nextRejection = validateSelectedFile(selected);
      setFile(selected);
      setRejection(nextRejection);
      setFileError(null);
      setSendFailed(false);
      // O nome vem do arquivo escolhido e pode ser alterado na etapa seguinte.
      if (!nextRejection) {
        setName(selected.fileName);
        setNameError(null);
      }
    } catch {
      setFileError("Não foi possível abrir o arquivo. Tente novamente.");
    } finally {
      isPickingRef.current = false;
    }
  }

  function goToDetails() {
    if (!file) {
      setFileError(MISSING_FILE_ERROR);
      return;
    }
    if (rejection) return;
    setStep(UPLOAD_STEP.DETAILS);
  }

  function goToReview() {
    const error = validateFileName(name);
    setNameError(error);
    if (!error) {
      setStepError(null);
      setStep(UPLOAD_STEP.REVIEW);
    }
  }

  async function handleSend() {
    if (isSending) return;
    setIsSending(true);
    setSendFailed(false);

    try {
      const result = await sendFile(
        {
          uri: file.uri,
          name: name.trim(),
          contentType: file.contentType,
          sizeBytes: file.sizeBytes ?? undefined,
        },
        context,
      );
      setSent({ ...result, name: name.trim() });
      onSent?.(result);
    } catch (error) {
      const outcome = describeSendError(error, file);

      if (outcome.kind === "forbidden") setModal("forbidden");
      else if (outcome.kind === "type" || outcome.kind === "size") {
        setRejection(outcome);
        setStep(UPLOAD_STEP.FILE);
      } else if (outcome.kind === "name") {
        setNameError(FILE_NAME_ERROR);
        setStep(UPLOAD_STEP.DETAILS);
      } else if (outcome.kind === "validation") {
        setStepError(outcome.message);
        setStep(UPLOAD_STEP.DETAILS);
      } else if (outcome.kind === "failure") setSendFailed(true);
    } finally {
      setIsSending(false);
    }
  }

  function handleStepPress(index) {
    if (!isSending && index < step) setStep(index);
  }

  if (sent) {
    return (
      <FileUploadResult
        file={{ name: sent.name, contentType: file.contentType, sizeBytes: file.sizeBytes }}
        onSendAnother={reset}
        onViewFiles={onViewFiles}
        status={status}
      />
    );
  }

  const footer = {
    [UPLOAD_STEP.FILE]: {
      secondary: { label: "Cancelar", onPress: requestExit },
      primary: { label: "Próximo", onPress: goToDetails, disabled: Boolean(rejection) },
    },
    [UPLOAD_STEP.DETAILS]: {
      secondary: { label: "Voltar", onPress: () => setStep(UPLOAD_STEP.FILE) },
      primary: { label: "Próximo", onPress: goToReview },
    },
    [UPLOAD_STEP.REVIEW]: {
      secondary: { label: "Voltar", onPress: () => setStep(UPLOAD_STEP.DETAILS), disabled: isSending },
      primary: {
        label: isSending ? "Enviando…" : sendFailed ? "Tentar novamente" : "Enviar arquivo",
        onPress: handleSend,
        disabled: isSending,
      },
    },
  }[step];

  return (
    <View style={styles.container}>
      <BackButton accessibilityLabel="Voltar para arquivos" onPress={requestExit} />
      <Text style={styles.title}>{title}</Text>
      <Stepper currentStep={step} onStepPress={handleStepPress} steps={UPLOAD_STEPS} />

      {step === UPLOAD_STEP.FILE ? (
        <FileSelectStep error={fileError} file={file} onPick={handlePick} rejection={rejection} />
      ) : step === UPLOAD_STEP.DETAILS ? (
        <FileDetailsStep
          name={name}
          nameError={nameError}
          onNameChange={(value) => {
            setName(value);
            setNameError(null);
          }}
          stepError={stepError}
        />
      ) : (
        <FileReviewStep file={file} name={name.trim()} sendFailed={sendFailed} />
      )}

      <View style={styles.footer}>
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          disabled={footer.secondary.disabled}
          label={footer.secondary.label}
          onPress={footer.secondary.onPress}
          size={BUTTON_SIZES.LARGE}
          style={styles.footerButton}
        />
        <Button
          disabled={footer.primary.disabled}
          label={footer.primary.label}
          onPress={footer.primary.onPress}
          size={BUTTON_SIZES.LARGE}
          style={styles.footerButton}
        />
      </View>

      <AppModal
        description="O arquivo selecionado e as informações preenchidas serão perdidos."
        iconName="alert"
        onRequestClose={() => setModal(null)}
        primaryAction={{ label: "Descartar envio", onPress: onExit }}
        secondaryAction={{ label: "Continuar editando" }}
        title="Descartar este envio?"
        visible={modal === "discard"}
      />
      <AppModal
        description="Seu perfil não pode enviar arquivos para a rede."
        iconName="alert"
        onRequestClose={() => setModal(null)}
        primaryAction={{ label: "Entendi" }}
        title="Sem permissão para enviar"
        visible={modal === "forbidden"}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  title: { ...typography.h3, ...fontVariants.inter.bold, color: colors.text.input },
  footer: { flexDirection: "row", gap: 12 },
  footerButton: { flex: 1, borderRadius: 10 },
});
