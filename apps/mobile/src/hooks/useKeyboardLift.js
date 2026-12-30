import { createContext, useContext, useEffect, useState } from "react";
import { Keyboard, Platform, useWindowDimensions } from "react-native";
import * as SafeArea from "react-native-safe-area-context";

// Sem o provedor da área segura, só a altura lida no aviso do teclado vale.
const FrameContext = SafeArea.SafeAreaFrameContext ?? createContext(null);
const InsetsContext = SafeArea.SafeAreaInsetsContext ?? createContext(null);

/**
 * Quanto o que fica fixo na base da tela precisa subir para terminar logo acima do
 * teclado. A tela já reserva a área segura de baixo (`bottomInset`).
 *
 * - iPhone: a janela nunca encolhe, e a altura do teclado inclui a área segura de baixo.
 * - Android: a altura já vem sem a barra de navegação. Em parte dos aparelhos, o sistema
 *   também encolhe o app quando o teclado abre: esse pedaço já subiu sozinho.
 *
 * @param {object} sizes
 * @param {number} sizes.keyboardHeight altura do teclado informada pelo sistema.
 * @param {number} sizes.windowHeight altura da janela, que não muda com o teclado.
 * @param {number} sizes.appHeight altura que o app ocupa com o teclado aberto.
 * @param {number} sizes.bottomInset área segura de baixo.
 */
export function keyboardLiftOf({ keyboardHeight, windowHeight, appHeight, bottomInset }) {
  const alreadyCovered = Platform.OS === "ios" ? bottomInset : Math.max(0, windowHeight - appHeight);

  return Math.max(0, keyboardHeight - alreadyCovered);
}

/** Altura do app inteiro neste instante, ou `undefined` se não der para medir. */
function appHeightFrom(node) {
  return node?.ownerDocument?.documentElement?.getBoundingClientRect?.().height;
}

/**
 * Para o que fica fixo na base da tela, fora de uma rolagem, como o campo de escrever do
 * Chat: a altura do teclado aberto e quanto subir para ficar logo acima dele. Numa tela
 * com rolagem, use o `KeyboardAwareScrollView`; numa folha, o `BottomSheet`.
 *
 * A altura do app é lida no próprio aviso do teclado, porque a da área segura
 * (`SafeAreaFrameContext`) chega um instante depois: sem essa leitura, o campo piscaria no
 * alto da tela nos aparelhos em que o app encolhe. As duas valem, e a menor ganha.
 *
 * @param {import("react").RefObject<import("react-native").View | null>} ref qualquer
 *   elemento da tela, para chegar à raiz do app.
 * @returns {{ keyboardHeight: number, lift: number }}
 */
export default function useKeyboardLift(ref) {
  const frame = useContext(FrameContext);
  const insets = useContext(InsetsContext);
  const { height: windowHeight } = useWindowDimensions();
  // A tela pode abrir com o teclado já aberto, vindo de uma busca.
  const [keyboard, setKeyboard] = useState(() => ({ height: Keyboard.metrics?.()?.height ?? 0 }));

  useEffect(() => {
    // No iPhone, o aviso chega antes de o teclado se mover; no Android, só o de depois existe.
    const isIos = Platform.OS === "ios";
    const show = Keyboard.addListener(isIos ? "keyboardWillShow" : "keyboardDidShow", (event) =>
      setKeyboard({
        height: event?.endCoordinates?.height ?? 0,
        appHeight: appHeightFrom(ref.current),
      }),
    );
    const hide = Keyboard.addListener(isIos ? "keyboardWillHide" : "keyboardDidHide", () =>
      setKeyboard({ height: 0 }),
    );

    return () => {
      show?.remove?.();
      hide?.remove?.();
    };
  }, [ref]);

  const appHeight = Math.min(frame?.height || windowHeight, keyboard.appHeight || windowHeight);
  const lift = keyboardLiftOf({
    keyboardHeight: keyboard.height,
    windowHeight,
    appHeight,
    bottomInset: insets?.bottom ?? 0,
  });

  return { keyboardHeight: Math.max(0, keyboard.height), lift };
}
