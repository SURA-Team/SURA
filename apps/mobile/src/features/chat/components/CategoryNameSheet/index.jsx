import { useContext, useState } from "react";
import { KeyboardAvoidingView, Modal, Platform, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import TextField from "@/components/ui/TextField";
import {
  CATEGORY_NAME_MAX_LENGTH,
  CATEGORY_REFUSAL,
  validateCategoryName,
} from "@/features/chat/message-categories-model";
import { colors, fontVariants } from "@/theme";

const NO_INSETS = Object.freeze({ top: 0, right: 0, bottom: 0, left: 0 });

/** Aviso do nome repetido (CHAT 34.13, cenário 3.5). */
export const CATEGORY_NAME_TAKEN_MESSAGE = "Já existe uma categoria com esse nome";

/**
 * "Nova categoria" (SPEC-034, T062; CHAT 34.13): folha com o campo "Nome da
 * categoria", "Criar categoria" e "Cancelar".
 *
 * - `onSubmit(name)` cria a categoria (`useMessageCategories().createCategory`)
 *   e resolve com o resultado `{ ok, refusal, category }`. Enquanto corre, o
 *   botão mostra o carregamento.
 * - Nome repetido (`NAME_TAKEN`): a folha fica aberta, com o campo em erro e o
 *   aviso do frame; "Criar categoria" fica indisponível até o nome mudar.
 * - Criada: `onCreated(category)`, e quem usa fecha a folha.
 * - Outras recusas e falhas vão a `onFailure(result | error)`, para quem usa
 *   avisar. A recusa da 21ª categoria (cenário 3.6) e renomear (cenário 3.3)
 *   esperam o frame da UX/UI (T065 e T066).
 * - O nome vazio, só com espaços ou com caractere de controle não é enviado
 *   ("Criar categoria" indisponível); o campo aceita até 40 caracteres
 *   (`MessageCategoryInput`). O frame não traz aviso para esses casos.
 *
 * `children` fica dentro do `Modal` da folha, para uma folha aberta por cima
 * dela (como esta, aberta de "Categorizar").
 *
 * @param {object} props
 * @param {boolean} props.visible
 * @param {(name: string) => Promise<{ ok: boolean, refusal?: string, category?: object }>} props.onSubmit
 * @param {(category: object) => void} props.onCreated
 * @param {(outcome: object) => void} [props.onFailure]
 * @param {() => void} props.onClose
 */
export default function CategoryNameSheet({ visible, onSubmit, onCreated, onFailure, onClose }) {
  // Sem o provedor (testes), a folha usa só o espaço do frame.
  const insets = useContext(SafeAreaInsetsContext) ?? NO_INSETS;
  const [name, setName] = useState("");
  const [takenName, setTakenName] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [wasVisible, setWasVisible] = useState(visible);

  // Cada abertura começa com o campo vazio.
  if (visible !== wasVisible) {
    setWasVisible(visible);
    if (visible) {
      setName("");
      setTakenName(null);
      setSubmitting(false);
    }
  }

  const checked = validateCategoryName(name);
  const isTaken = takenName !== null && takenName === checked.name;
  const canSubmit = !checked.problem && !isTaken && !submitting;

  async function submit() {
    if (!canSubmit) return;

    setSubmitting(true);
    let outcome;
    try {
      outcome = await onSubmit?.(name);
    } catch (error) {
      setSubmitting(false);
      onFailure?.(error);
      return;
    }
    setSubmitting(false);

    if (outcome?.ok) onCreated?.(outcome.category);
    else if (outcome?.refusal === CATEGORY_REFUSAL.NAME_TAKEN) setTakenName(checked.name);
    else if (outcome?.refusal !== CATEGORY_REFUSAL.BUSY) onFailure?.(outcome);
  }

  const close = submitting ? () => {} : onClose;

  return (
    <Modal animationType="fade" onRequestClose={close} statusBarTranslucent transparent visible={visible}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={styles.flex}>
        <Pressable accessibilityLabel="Fechar" onPress={close} style={styles.overlay}>
          <Pressable onPress={() => {}} style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 32) }]}>
            <View style={styles.handle} />
            <Text accessibilityRole="header" style={styles.title}>
              Nova categoria
            </Text>
            {/* O campo é o TextField do Design System (regra do lint do app): a
                borda e as cores do erro são as dele, não as do CHAT 34.13. */}
            <TextField
              accessibilityState={{ disabled: submitting }}
              autoFocus
              editable={!submitting}
              error={isTaken ? CATEGORY_NAME_TAKEN_MESSAGE : undefined}
              label="NOME DA CATEGORIA"
              maxLength={CATEGORY_NAME_MAX_LENGTH}
              onChangeText={setName}
              onSubmitEditing={submit}
              returnKeyType="done"
              value={name}
            />
            <Button
              buttonStyle={BUTTON_STYLES.PRIMARY}
              disabled={!canSubmit && !submitting}
              label="Criar categoria"
              loading={submitting}
              loadingLabel="Criando…"
              onPress={submit}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
              textStyle={styles.buttonText}
            />
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              disabled={submitting}
              label="Cancelar"
              onPress={onClose}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
              textStyle={styles.buttonText}
            />
          </Pressable>
        </Pressable>
      </KeyboardAvoidingView>
    </Modal>
  );
}

// Valores do CHAT 34.13.
const styles = StyleSheet.create({
  flex: { flex: 1 },
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: "rgba(19, 25, 39, 0.5)",
  },
  sheet: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    alignItems: "stretch",
    gap: 6,
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    alignSelf: "center",
    borderRadius: 2,
    backgroundColor: colors.palette.grey[300],
  },
  title: {
    fontSize: 18,
    lineHeight: 26,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  button: { borderRadius: 12 },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
});
