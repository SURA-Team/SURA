import { useContext, useEffect, useRef, useState } from "react";
import { Keyboard, Platform, StyleSheet, Text, TextInput, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import Button, { BUTTON_CONTENTS, BUTTON_SIZES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { editSaveErrorOf } from "@/features/chat/message-change-feedback";
import { exceedsMessageLimit, isSendableText } from "@/features/chat/message-model";
import { markUserInteraction } from "@/services/chat/realtime/user-activity";
import { colors, fontVariants } from "@/theme";
import EditingBanner from "./EditingBanner";

// Aviso do limite de tamanho (cenário 1.6; decisão da PO de 2026-11-26). O
// frame não desenha o aviso: texto e posição a confirmar com a UX/UI.
export const MESSAGE_LIMIT_NOTICE = "A mensagem passou do limite de 4.000 caracteres.";

const SEND_BUTTON_SIZE = 44;

/**
 * Altura do teclado aberto. O aplicativo desenha de ponta a ponta, e o sistema
 * não encolhe a tela quando o teclado abre: o rodapé da conversa sobe por
 * conta própria, como o `KeyboardAwareScrollView` faz nas telas com rolagem.
 */
function useKeyboardHeight() {
  const [height, setHeight] = useState(0);

  useEffect(() => {
    const showEvent = Platform.OS === "ios" ? "keyboardWillShow" : "keyboardDidShow";
    const hideEvent = Platform.OS === "ios" ? "keyboardWillHide" : "keyboardDidHide";
    const show = Keyboard.addListener(showEvent, (event) =>
      setHeight(event?.endCoordinates?.height ?? 0),
    );
    const hide = Keyboard.addListener(hideEvent, () => setHeight(0));

    return () => {
      show?.remove?.();
      hide?.remove?.();
    };
  }, []);

  return height;
}

/**
 * `Chat / Campo de escrever` (SPEC-024; CHAT 24.05 e 24.06), só para quem
 * escreve na conversa: a tela o esconde por `viewer.canPublish` e `readOnly`
 * (CHAT 24.08), e a regra vale no servidor (princípio VIII).
 *
 * - O botão de enviar só fica ativo com texto que não seja só espaços
 *   (cenário 1.5).
 * - Acima de 4.000 caracteres, contados por ponto de código como no servidor
 *   (pesquisa, R10), o aviso do limite aparece e o envio não acontece
 *   (cenário 1.6).
 * - Ao enviar, o campo é esvaziado na hora; um segundo toque antes disso não
 *   encontra texto, e a mensagem é enviada uma vez só (caso de borda do toque
 *   duplo).
 * - Digitar conta como interação para a conexão em tempo real (ADR-043, item 4).
 *
 * O campo fica fixo acima do teclado, fora de uma rolagem; por isso é um
 * `TextInput` próprio, na lista de exceções do `eslint.config.js`.
 *
 * SPEC-031 (T042 e T044; CHAT 31.05): com `edit` em edição, o campo mostra a
 * faixa "Editando mensagem" e o texto da edição, e o botão vira o salvar, que
 * fica desabilitado sem `edit.canSave` (texto vazio, só espaços ou igual ao
 * atual; DEC-100 q1), sem mensagem de erro. O estado da edição é de
 * `useMessageEditDraft`; o texto que estava sendo escrito volta depois. Se
 * salvar falha, o campo continua em edição com o rascunho, e o erro aparece
 * logo acima da linha do campo (CHAT 31.17).
 *
 * @param {(body: string) => boolean} onSend recebe o texto como foi escrito.
 * @param {ReturnType<import("@/features/chat/useMessageEditDraft").default>} [edit]
 */
export default function Composer({ onSend, edit }) {
  const [text, setText] = useState("");
  const [isFocused, setIsFocused] = useState(false);
  // O texto atual para o toque no botão, que pode chegar antes da nova
  // renderização (toque duplo).
  const textRef = useRef("");
  const insets = useContext(SafeAreaInsetsContext);
  const keyboardHeight = useKeyboardHeight();
  // O layout do Chat já reserva a área segura inferior abaixo do rodapé.
  const keyboardInset = Math.max(0, keyboardHeight - (insets?.bottom ?? 0));
  const isEditing = Boolean(edit?.isEditing);
  const inputRef = useRef(null);
  const editingId = isEditing ? edit.messageId : null;

  // O campo recebe o foco ao abrir a edição (CHAT 31.05).
  useEffect(() => {
    if (editingId) inputRef.current?.focus?.();
  }, [editingId]);

  const shownText = isEditing ? edit.draft : text;
  const overLimit = exceedsMessageLimit(shownText);
  const canSend = isEditing ? Boolean(edit.canSave) : isSendableText(text);
  const saveError = isEditing ? editSaveErrorOf(edit) : null;

  function handleChange(value) {
    textRef.current = value;
    setText(value);
    markUserInteraction();
  }

  function handleEditChange(value) {
    edit.setDraft(value);
    markUserInteraction();
  }

  function handleSend() {
    if (isEditing) {
      edit.save();
      return;
    }

    const body = textRef.current;
    if (!isSendableText(body)) return;

    textRef.current = "";
    setText("");
    onSend?.(body);
  }

  return (
    <View style={[styles.container, { paddingBottom: 8 + keyboardInset }]}>
      {overLimit ? (
        <Text accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.limit}>
          {MESSAGE_LIMIT_NOTICE}
        </Text>
      ) : null}
      {isEditing ? <EditingBanner onCancel={edit.cancel} original={edit.original} /> : null}
      {saveError ? (
        <View accessibilityLiveRegion="polite" accessibilityRole="alert" accessible style={styles.saveError}>
          <Icon color={colors.palette.red[700]} name="alert-circle" size={16} />
          <Text style={styles.saveErrorText}>{saveError}</Text>
        </View>
      ) : null}
      <View style={styles.row}>
        <TextInput
          accessibilityLabel="Escreva uma mensagem"
          multiline
          onBlur={() => setIsFocused(false)}
          onChangeText={isEditing ? handleEditChange : handleChange}
          onFocus={() => setIsFocused(true)}
          placeholder="Escreva uma mensagem"
          placeholderTextColor={colors.text.placeholder}
          ref={inputRef}
          style={[styles.input, (isFocused || shownText.length > 0) && styles.inputActive]}
          textAlignVertical="center"
          value={shownText}
        />
        <Button
          accessibilityLabel={isEditing ? "Salvar edição" : "Enviar mensagem"}
          content={BUTTON_CONTENTS.ICON_ONLY}
          disabled={!canSend}
          iconColor={canSend ? colors.text.onBrand : colors.palette.grey[500]}
          iconLeft={isEditing ? "check" : "send"}
          onPress={handleSend}
          size={BUTTON_SIZES.MEDIUM}
          style={[styles.send, canSend ? styles.sendActive : styles.sendInactive]}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingTop: 8,
    paddingHorizontal: 12,
    gap: 6,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  row: { flexDirection: "row", alignItems: "flex-end", gap: 8 },
  input: {
    flex: 1,
    minHeight: SEND_BUTTON_SIZE,
    maxHeight: 120,
    paddingHorizontal: 16,
    paddingTop: 11,
    paddingBottom: 11,
    borderRadius: 22,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.brown[100],
    fontSize: 16,
    lineHeight: 22,
    ...fontVariants.inter.regular,
    color: colors.text.input,
  },
  inputActive: {
    borderWidth: 2,
    borderColor: colors.palette.primary[600],
    paddingHorizontal: 15,
    paddingTop: 10,
    paddingBottom: 10,
  },
  send: {
    alignSelf: "flex-end",
    width: SEND_BUTTON_SIZE,
    height: SEND_BUTTON_SIZE,
    borderRadius: SEND_BUTTON_SIZE / 2,
    paddingHorizontal: 0,
    // O estado inativo tem cor própria (CHAT 24.05), sem a transparência
    // padrão do botão desabilitado.
    opacity: 1,
  },
  sendActive: {
    borderColor: colors.palette.primary[600],
    backgroundColor: colors.palette.primary[600],
  },
  sendInactive: {
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.grey[200],
  },
  // Falha ao salvar a edição (CHAT 31.17, "Erro").
  saveError: { flexDirection: "row", alignItems: "center", gap: 6 },
  saveErrorText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
  },
  limit: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
  },
});
