import { useRef, useState } from "react";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineNotice from "@/components/ui/InlineNotice";
import TextField from "@/components/ui/TextField";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import { TASK_CHANGE_FAILURE } from "@/features/tasks/task-actions-model";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import { requestTaskChange } from "@/features/tasks/task-change-request";
import {
  returnTask,
  TASK_RETURN_REASON_MAX_LENGTH,
  TASK_VALIDATION_REASONS,
} from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

// Textos dos frames TAR 36.21 e 36.22. Os marcados com PENDENTE não estão nos
// frames e ficam para a UX/UI confirmar (conferência da T062).
const TEXTS = Object.freeze({
  title: (name) => `Devolver a ${name}`,
  description: (name) =>
    `A tarefa volta para quem criou e sai da sua lista. ${name} vai ver o motivo.`,
  label: "MOTIVO",
  placeholder: "Ex.: Estou sem escada no turno da noite",
  required: "Escreva o motivo para devolver.",
  submit: "Devolver tarefa",
  cancel: "Cancelar",
  // PENDENTE (UX/UI): a folha sem o nome de quem criou (Serviço de Usuários fora do
  // ar), enquanto envia, sem conexão e com falha do servidor.
  titleWithoutName: "Devolver a quem criou",
  descriptionWithoutName:
    "A tarefa volta para quem criou e sai da sua lista. Quem criou vai ver o motivo.",
  invalid: `Use um motivo de até ${TASK_RETURN_REASON_MAX_LENGTH} caracteres.`,
  submitting: "Devolvendo…",
  offline: "Sem internet. Devolver volta quando a internet voltar. O motivo continua aqui.",
  serverError: "Não foi possível devolver a tarefa. O motivo continua aqui. Tente novamente.",
});

/**
 * Folha "Devolver a <quem criou>" (SPEC-036, história 4; frames TAR 36.21 e 36.22):
 * o motivo obrigatório e a confirmação. Quem usa a monta só enquanto está aberta,
 * para cada abertura começar sem motivo.
 *
 * Sem conexão e nas falhas do servidor, a folha continua aberta com o motivo. Os
 * demais resultados são de quem usa, que fecha a folha.
 *
 * @param {object} task `Task` do contrato, recebida por quem está vendo.
 * @param {boolean} isOffline devolver fica indisponível.
 * @param {() => void} onReturned a tarefa saiu da lista de quem devolveu.
 * @param {(task: object) => void} onRefused a tarefa mudou (409, 412 e 428): recebe
 * como ela está agora.
 * @param {() => void} onUnavailable a tarefa saiu da vista de quem pede (404).
 * @param {() => void} onOffline o pedido não saiu.
 * @param {() => void} onClose cancelar, tocar fora ou o voltar do Android.
 */
export default function ReturnTaskSheet({
  task,
  context,
  isOffline,
  onReturned,
  onRefused,
  onUnavailable,
  onOffline,
  onClose,
}) {
  const insets = useSafeAreaInsets();
  const [reason, setReason] = useState("");
  const [fieldError, setFieldError] = useState(null);
  const [hasServerError, setHasServerError] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isFocused, setIsFocused] = useState(false);
  // O estado do React só muda no próximo render: a trava do toque duplo é síncrona.
  const submittingRef = useRef(false);

  const creatorName = task.createdBy?.name;
  const title = creatorName ? TEXTS.title(creatorName) : TEXTS.titleWithoutName;
  const isSubmitDisabled = isOffline || isSubmitting;

  function close() {
    // Durante o envio, sair não desfaz a devolução: espera a resposta.
    if (!submittingRef.current) onClose();
  }

  function changeReason(value) {
    setReason(value);
    setFieldError(null);
  }

  async function submit() {
    if (submittingRef.current || isOffline) return;
    if (!reason.trim()) {
      setFieldError(TEXTS.required);
      return;
    }

    submittingRef.current = true;
    setIsSubmitting(true);
    setHasServerError(false);
    const { failure, freshTask, error } = await requestTaskChange(task.id, context, () =>
      returnTask(task.id, reason.trim(), task.version, context),
    );
    submittingRef.current = false;
    setIsSubmitting(false);

    switch (failure) {
      case null:
        onReturned();
        return;
      case TASK_CHANGE_FAILURE.CHANGED:
        onRefused(freshTask);
        return;
      case TASK_CHANGE_FAILURE.UNAVAILABLE:
        onUnavailable();
        return;
      case TASK_CHANGE_FAILURE.OFFLINE:
        onOffline();
        return;
      case TASK_CHANGE_FAILURE.SESSION_ENDED:
        // O app já foi para o login.
        onClose();
        return;
      case TASK_CHANGE_FAILURE.VALIDATION:
        setFieldError(
          error.details?.reason === TASK_VALIDATION_REASONS.REQUIRED
            ? TEXTS.required
            : TEXTS.invalid,
        );
        return;
      default:
        setHasServerError(true);
    }
  }

  return (
    <Modal animationType="fade" onRequestClose={close} statusBarTranslucent transparent visible>
      <View style={styles.overlay}>
        {/* A rolagem acrescenta a altura do teclado embaixo, e a folha sobe com ela. */}
        <KeyboardAwareScrollView
          bounces={false}
          contentContainerStyle={styles.scroll}
          showsVerticalScrollIndicator={false}
        >
          <Pressable
            accessibilityLabel="Fechar"
            accessibilityRole="button"
            onPress={close}
            style={styles.outside}
          />
          <View
            accessibilityViewIsModal
            style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 32) }]}
          >
            <View style={styles.handle} />
            <Text accessibilityRole="header" style={styles.title}>
              {title}
            </Text>
            <Text style={styles.description}>
              {creatorName ? TEXTS.description(creatorName) : TEXTS.descriptionWithoutName}
            </Text>
            {isOffline ? (
              <OfflineBanner icon="wifi-off" iconSize={20} message={TEXTS.offline} />
            ) : null}
            {hasServerError ? <InlineNotice message={TEXTS.serverError} /> : null}
            <TextField
              autoCapitalize="sentences"
              disabled={isSubmitting}
              error={fieldError}
              errorTone="task"
              inputStyle={[styles.input, isFocused && styles.inputFocused]}
              label={TEXTS.label}
              labelStyle={styles.label}
              maxLength={TASK_RETURN_REASON_MAX_LENGTH}
              multiline
              onBlur={() => setIsFocused(false)}
              onChangeText={changeReason}
              onFocus={() => setIsFocused(true)}
              placeholder={TEXTS.placeholder}
              value={reason}
            />
            <Button
              disabled={isSubmitDisabled}
              label={isSubmitting ? TEXTS.submitting : TEXTS.submit}
              onPress={submit}
              size={BUTTON_SIZES.LARGE}
              {...taskButtonStyles({ disabled: isSubmitDisabled })}
            />
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              disabled={isSubmitting}
              label={TEXTS.cancel}
              onPress={close}
              size={BUTTON_SIZES.LARGE}
            />
          </View>
        </KeyboardAwareScrollView>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: { flex: 1, backgroundColor: colors.overlay.modal },
  scroll: { flexGrow: 1 },
  outside: { flexGrow: 1 },
  sheet: {
    paddingHorizontal: 16,
    paddingTop: 10,
    gap: 12,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    borderRadius: 2,
    alignSelf: "center",
    backgroundColor: colors.palette.grey[300],
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 18,
    lineHeight: 26,
    color: colors.palette.grey[900],
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[600],
  },
  label: {
    fontSize: 13,
    lineHeight: 19,
    letterSpacing: 0,
    color: colors.palette.grey[600],
  },
  // A borda tem 2 também fora de foco, para o texto não se mover ao tocar.
  input: {
    height: "auto",
    minHeight: 96,
    maxHeight: 192,
    paddingTop: 13,
    paddingBottom: 13,
    borderWidth: 2,
    borderRadius: 12,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  inputFocused: { borderColor: colors.brand.primary },
});
