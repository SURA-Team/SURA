import { useContext, useEffect, useRef, useState } from "react";
import { Keyboard, Platform, StyleSheet, Text, TextInput, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import Button, { BUTTON_CONTENTS, BUTTON_SIZES } from "@/components/ui/Button";
import FormatToolbar, { appliedFormats } from "@/features/chat/components/FormatToolbar";
import { applyFormat } from "@/features/chat/markdown/apply-format";
import { exceedsMessageLimit, isSendableText } from "@/features/chat/message-model";
import { markUserInteraction } from "@/services/chat/realtime/user-activity";
import { colors, fontVariants } from "@/theme";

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
 * - Com texto selecionado, a barra de formatação aparece acima do campo
 *   (SPEC-032, FR-001a; CHAT 32.02). Cada botão aplica a marcação à seleção
 *   por `applyFormat`, e o texto continua selecionado, com o botão do formato
 *   aplicado ativo. Sem seleção, a barra não aparece (CHAT 32.01 e 32.03).
 *
 * O campo fica fixo acima do teclado, fora de uma rolagem; por isso é um
 * `TextInput` próprio, na lista de exceções do `eslint.config.js`.
 *
 * @param {(body: string) => boolean} onSend recebe o texto como foi escrito.
 */
export default function Composer({ onSend }) {
  const [text, setText] = useState("");
  const [isFocused, setIsFocused] = useState(false);
  // O texto atual para o toque no botão, que pode chegar antes da nova
  // renderização (toque duplo).
  const textRef = useRef("");
  // Seleção do campo, para a barra de formatação. `forcedSelection` só vale
  // depois de um botão de formatação, até o campo informar a seleção nova.
  const [selection, setSelection] = useState({ start: 0, end: 0 });
  const [forcedSelection, setForcedSelection] = useState(null);
  const insets = useContext(SafeAreaInsetsContext);
  const keyboardHeight = useKeyboardHeight();
  // O layout do Chat já reserva a área segura inferior abaixo do rodapé.
  const keyboardInset = Math.max(0, keyboardHeight - (insets?.bottom ?? 0));

  const overLimit = exceedsMessageLimit(text);
  const canSend = isSendableText(text);
  const hasSelection = text.length > 0 && selection.start !== selection.end;

  function handleChange(value) {
    textRef.current = value;
    setText(value);
    markUserInteraction();
  }

  function handleSelectionChange(event) {
    const next = event?.nativeEvent?.selection;
    if (!next) return;
    setSelection({ start: next.start, end: next.end });
    setForcedSelection(null);
  }

  function handleFormat(format) {
    const result = applyFormat(textRef.current, selection, format);
    textRef.current = result.text;
    setText(result.text);
    setSelection(result.selection);
    setForcedSelection(result.selection);
    markUserInteraction();
  }

  function handleSend() {
    const body = textRef.current;
    if (!isSendableText(body)) return;

    textRef.current = "";
    setText("");
    setSelection({ start: 0, end: 0 });
    setForcedSelection(null);
    onSend?.(body);
  }

  return (
    <View style={[styles.container, { paddingBottom: 8 + keyboardInset }]}>
      {overLimit ? (
        <Text accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.limit}>
          {MESSAGE_LIMIT_NOTICE}
        </Text>
      ) : null}
      {hasSelection ? (
        <View style={styles.toolbar}>
          <FormatToolbar active={appliedFormats(text, selection)} onFormat={handleFormat} />
        </View>
      ) : null}
      <View style={styles.row}>
        <TextInput
          accessibilityLabel="Escreva uma mensagem"
          multiline
          onBlur={() => setIsFocused(false)}
          onChangeText={handleChange}
          onFocus={() => setIsFocused(true)}
          onSelectionChange={handleSelectionChange}
          placeholder="Escreva uma mensagem"
          placeholderTextColor={colors.text.placeholder}
          selection={forcedSelection ?? undefined}
          style={[styles.input, (isFocused || text.length > 0) && styles.inputActive]}
          textAlignVertical="center"
          value={text}
        />
        <Button
          accessibilityLabel="Enviar mensagem"
          content={BUTTON_CONTENTS.ICON_ONLY}
          disabled={!canSend}
          iconColor={canSend ? colors.text.onBrand : colors.palette.grey[500]}
          iconLeft="send"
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
  // 8 pontos entre a barra e o campo (CHAT 32.02), com o `gap` de 6.
  toolbar: { marginBottom: 2 },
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
  limit: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
  },
});
