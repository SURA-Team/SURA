import { createContext, useContext, useEffect, useState } from "react";
import { Keyboard, Modal, Platform, Pressable, StyleSheet, Text, View } from "react-native";
import * as SafeArea from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

// As margens da área segura, quando há provedor; sem ele, a margem é a mínima.
const InsetsContext = SafeArea.SafeAreaInsetsContext ?? createContext(null);

/** Folga entre o topo da tela (abaixo da área segura) e a folha erguida pelo teclado. */
const KEYBOARD_TOP_GAP = 8;

// No iOS, o aviso chega antes de o teclado se mover; no Android, só o de depois existe.
const KEYBOARD_SHOW_EVENT = Platform.OS === "ios" ? "keyboardWillShow" : "keyboardDidShow";
const KEYBOARD_HIDE_EVENT = Platform.OS === "ios" ? "keyboardWillHide" : "keyboardDidHide";

/**
 * O conteúdo fica num componente próprio para ser desmontado com a folha: cada
 * abertura começa sem a posição de um teclado anterior.
 */
function SheetContent({ title, titleInset, onClose, children, footer }) {
  const insets = useContext(InsetsContext);
  const [overlayLayout, setOverlayLayout] = useState(null);
  const [keyboardTop, setKeyboardTop] = useState(null);

  // O teclado não empurra o conteúdo de um `Modal`: a folha sobe sozinha, para
  // o campo em foco e o rodapé continuarem visíveis.
  useEffect(() => {
    const show = Keyboard.addListener(KEYBOARD_SHOW_EVENT, (event) => {
      setKeyboardTop(event.endCoordinates.screenY);
    });
    const hide = Keyboard.addListener(KEYBOARD_HIDE_EVENT, () => setKeyboardTop(null));

    return () => {
      show.remove();
      hide.remove();
    };
  }, []);

  // Se a janela já encolheu com o teclado, a camada termina acima dele e nada
  // precisa subir.
  const keyboardLift =
    overlayLayout && keyboardTop !== null
      ? Math.max(0, overlayLayout.y + overlayLayout.height - keyboardTop)
      : 0;
  const sheetSize =
    keyboardLift > 0
      ? {
          maxHeight: Math.max(
            0,
            overlayLayout.height - keyboardLift - (insets?.top ?? 0) - KEYBOARD_TOP_GAP,
          ),
          paddingBottom: 16,
        }
      : { paddingBottom: Math.max(insets?.bottom ?? 0, 32) };

  return (
    <View
      onLayout={(event) => setOverlayLayout(event.nativeEvent.layout)}
      style={[styles.overlay, keyboardLift > 0 && { paddingBottom: keyboardLift }]}
      testID="bottom-sheet-overlay"
    >
      {/* Irmão da folha, e não em volta dela: um toque dentro não fecha, e o
          leitor de tela alcança o conteúdo. Para ele, quem fecha é o "x". */}
      <Pressable
        accessible={false}
        importantForAccessibility="no"
        onPress={onClose}
        style={StyleSheet.absoluteFill}
        testID="bottom-sheet-backdrop"
      />
      <View
        accessibilityViewIsModal
        onAccessibilityEscape={onClose}
        style={[styles.sheet, sheetSize]}
        testID="bottom-sheet"
      >
        <View style={styles.handle} />
        <Text accessibilityRole="header" style={[styles.title, titleInset && styles.titleInset]}>
          {title}
        </Text>

        <KeyboardAwareScrollView
          bounces={false}
          contentContainerStyle={styles.content}
          // A folha já subiu: desconta a margem que a rolagem soma pelo teclado.
          extraBottomInset={-keyboardLift}
          showsVerticalScrollIndicator={false}
          style={styles.scroll}
        >
          {children}
        </KeyboardAwareScrollView>

        {footer ? <View style={styles.footer}>{footer}</View> : null}

        <Pressable
          accessibilityLabel="Fechar"
          accessibilityRole="button"
          onPress={onClose}
          style={({ pressed }) => [styles.close, pressed && styles.pressed]}
        >
          <Icon color={colors.palette.grey[900]} name="x" size={20} />
        </Pressable>
      </View>
    </View>
  );
}

/**
 * Folha ancorada na base da tela, com alça, título, "x", conteúdo que rola e
 * rodapé fixo (USR 15.06 a 15.08 e 15.20).
 *
 * Só fecha pelo "x", pelo toque fora e pelo voltar do aparelho, todos em
 * `onClose`. Aplicar ou descartar o que foi escolhido é de quem usa. Para uma
 * lista que escolhe no primeiro toque, use o `OptionSheet`.
 *
 * @param {() => void} [onDismiss] a folha saiu da tela; o Android não avisa.
 * @param {React.ReactNode} [footer] ações, uma abaixo da outra.
 * @param {boolean} [titleInset] título recuado, como nos filtros de Usuários
 *   (USR 15.06); com `false`, ele se alinha ao conteúdo (CHAT 29.01 e 33.05).
 */
export default function BottomSheet({ visible, title, titleInset = true, onClose, onDismiss, children, footer }) {
  return (
    <Modal
      animationType="fade"
      onDismiss={onDismiss}
      onRequestClose={onClose}
      onShow={() => Keyboard.dismiss()}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <SheetContent footer={footer} onClose={onClose} title={title} titleInset={titleInset}>
        {children}
      </SheetContent>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: colors.overlay.modal,
  },
  // No computador, a folha para na largura do conteúdo das telas.
  sheet: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    maxHeight: "90%",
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
  // A margem da direita livra o "x", que fica por cima.
  title: {
    marginRight: 32,
    fontSize: 18,
    lineHeight: 26,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  titleInset: { marginLeft: 20 },
  scroll: { flexGrow: 0, flexShrink: 1 },
  content: { gap: 12 },
  footer: { gap: 12 },
  close: {
    position: "absolute",
    top: 17,
    right: 4,
    width: 44,
    height: 44,
    alignItems: "center",
    justifyContent: "center",
  },
  pressed: { opacity: 0.72 },
});
