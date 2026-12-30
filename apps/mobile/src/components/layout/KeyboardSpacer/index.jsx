import { useCallback, useLayoutEffect, useRef, useState } from "react";
import { Dimensions, Keyboard, Platform, View } from "react-native";
import { colors } from "@/theme";

/**
 * Quanto do espaço o teclado cobre: a distância entre onde o espaço termina e onde o teclado
 * começa. O que o sistema já subiu sozinho não entra na conta: a posição medida já mudou.
 *
 * O teclado é contado na tela do aparelho, e o app, na janela dele. As duas coincidem, menos:
 *
 * - em parte dos Androids, que contam o app a partir da base da barra de status: a raiz,
 *   desenhada atrás dela, começa num número negativo;
 * - em tela dividida, com a janela começando no meio da tela. A diferença entre as duas
 *   alturas acerta a conta, e a altura do teclado limita o resultado na metade de cima.
 *
 * @param {object} sizes
 * @param {{ screenY: number, height: number }} sizes.keyboard como o sistema informa.
 * @param {number} sizes.spacerBottom onde o espaço termina.
 * @param {{ top: number, bottom: number, height: number }} sizes.root o app inteiro.
 * @param {number} sizes.windowHeight altura da janela, que não muda com o teclado.
 * @param {number} sizes.screenHeight altura da tela do aparelho.
 */
export function keyboardSpaceOf({ keyboard, spacerBottom, root, windowHeight, screenHeight }) {
  const fillsWindow = Math.abs(root.height - windowHeight) < 1;
  const windowTop = fillsWindow ? screenHeight - windowHeight : 0;
  const keyboardTop = keyboard.screenY + Math.min(0, root.top) - windowTop;
  // Quando o app encolhe, a raiz muda antes das telas, e o espaço ainda está no lugar antigo.
  const covered = Math.min(spacerBottom, root.bottom) - keyboardTop;

  return Math.max(0, Math.min(covered, keyboard.height));
}

function measureSpace(spacer, keyboard) {
  const root = spacer?.ownerDocument?.documentElement?.getBoundingClientRect?.();
  if (!root || !keyboard) return 0;

  return keyboardSpaceOf({
    keyboard,
    spacerBottom: spacer.getBoundingClientRect().bottom,
    root,
    windowHeight: Dimensions.get("window").height,
    screenHeight: Dimensions.get("screen").height,
  });
}

/**
 * O espaço do teclado numa tela sem rolagem. Vem logo depois do que fica fixo na base, como o
 * campo de escrever do Chat, e o segura em cima do teclado; com ele fechado, não ocupa nada.
 * Numa tela com rolagem, use o `KeyboardAwareScrollView`; numa folha, o `BottomSheet`.
 *
 * Parte dos aparelhos encolhe o app quando o teclado abre, e parte não. Por isso ele não
 * deduz o espaço pela altura do teclado nem pela versão do sistema: mede onde a tela termina,
 * no aviso do teclado e a cada vez que muda de lugar, e cresce só o que falta.
 *
 * Precisa ser o último da coluna, com algo que encolha (`flex: 1`) acima do que é fixo.
 */
export default function KeyboardSpacer() {
  const spacerRef = useRef(null);
  const keyboardRef = useRef(null);
  const [height, setHeight] = useState(0);

  const fit = useCallback(() => {
    const next = measureSpace(spacerRef.current, keyboardRef.current);
    // Menos de um ponto não se vê, e segui-lo faria a medida correr atrás dela mesma.
    setHeight((current) => (Math.abs(next - current) < 1 ? current : next));
  }, []);

  useLayoutEffect(() => {
    const follow = (keyboard) => {
      keyboardRef.current = keyboard;
      fit();
    };
    const subscriptions = [
      // No iPhone, o aviso chega antes de o teclado se mover; no Android, só o de depois existe.
      Keyboard.addListener(Platform.OS === "ios" ? "keyboardWillShow" : "keyboardDidShow", (event) =>
        follow(event.endCoordinates),
      ),
      // Os dois: no iPhone, a tela que abre enquanto o teclado fecha só recebe o segundo.
      Keyboard.addListener("keyboardWillHide", () => follow(null)),
      Keyboard.addListener("keyboardDidHide", () => follow(null)),
    ];
    // A tela pode abrir com o teclado já aberto, vindo de uma busca. O `onLayout` mede.
    keyboardRef.current = Keyboard.metrics?.() ?? null;

    return () => subscriptions.forEach((subscription) => subscription?.remove?.());
  }, [fit]);

  return <View onLayout={fit} ref={spacerRef} style={{ height, flexShrink: 1, backgroundColor: colors.surface.default }} />;
}
