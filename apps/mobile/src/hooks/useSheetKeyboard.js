import { useEffect, useState } from "react";
import { Keyboard, Platform } from "react-native";

/**
 * Quanto uma folha dentro de um `Modal` precisa subir, porque o teclado não a empurra.
 *
 * `onOverlayLayout` vai no `onLayout` da camada que ocupa a janela inteira. A conta compara onde
 * ela termina com onde o teclado começa: se a janela já encolheu, `lift` é zero.
 */
export default function useSheetKeyboard() {
  const [overlay, setOverlay] = useState(null);
  const [keyboardTop, setKeyboardTop] = useState(null);

  useEffect(() => {
    // No iOS, o aviso chega antes de o teclado se mover; no Android, só o de depois existe.
    const moment = Platform.OS === "ios" ? "Will" : "Did";
    const show = Keyboard.addListener(`keyboard${moment}Show`, (event) => {
      setKeyboardTop(event.endCoordinates.screenY);
    });
    const hide = Keyboard.addListener(`keyboard${moment}Hide`, () => setKeyboardTop(null));

    return () => {
      show.remove();
      hide.remove();
    };
  }, []);

  const isKeyboardOpen = overlay !== null && keyboardTop !== null;

  return {
    isKeyboardOpen,
    lift: isKeyboardOpen ? Math.max(0, overlay.y + overlay.height - keyboardTop) : 0,
    overlayHeight: overlay?.height ?? 0,
    onOverlayLayout: (event) => setOverlay(event.nativeEvent.layout),
  };
}
