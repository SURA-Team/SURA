import { forwardRef, useCallback, useEffect, useImperativeHandle, useRef, useState } from "react";
import { Keyboard, ScrollView } from "react-native";
import { KeyboardFocusProvider } from "./KeyboardFocusContext";
import centerFocusedInput from "./center-focused-input";

/**
 * Rolagem que mantém o campo focado visível e centrado acima do teclado.
 *
 * Rolar é responsabilidade daqui, não do input: só o container conhece a área
 * visível, o deslocamento atual e o limite da rolagem. Os campos apenas avisam
 * que ganharam foco, pelo contexto, e nem sabem em que tela estão.
 *
 * O foco pode chegar antes de o teclado terminar de abrir — e aí a altura ainda
 * é desconhecida. Por isso a centralização acontece nos dois momentos: ao focar,
 * se o teclado já estiver aberto, e de novo quando ele avisa que abriu.
 *
 * Digitar não mexe na posição: só foco e teclado disparam o cálculo.
 */
const KeyboardAwareScrollView = forwardRef(function KeyboardAwareScrollView(
  {
    children,
    contentContainerStyle,
    extraBottomInset = 0,
    keyboardDismissMode = "on-drag",
    keyboardShouldPersistTaps = "handled",
    onScroll,
    ...scrollViewProps
  },
  ref,
) {
  const scrollViewRef = useRef(null);
  const focusedInputRef = useRef(null);
  const keyboardTopRef = useRef(null);
  const scrollOffsetRef = useRef(0);
  const contentHeightRef = useRef(0);
  const layoutHeightRef = useRef(0);
  const [keyboardInset, setKeyboardInset] = useState(0);

  useImperativeHandle(ref, () => scrollViewRef.current, []);

  const centerFocused = useCallback(() => {
    const input = focusedInputRef.current;
    const scrollView = scrollViewRef.current;
    if (!input?.measureInWindow || !scrollView?.measureInWindow) return;

    input.measureInWindow((_x, inputY, _inputWidth, inputHeight) => {
      scrollView.measureInWindow((_scrollX, scrollY, _scrollWidth, scrollHeight) => {
        const nextOffset = centerFocusedInput({
          input: { y: inputY, height: inputHeight },
          scroll: { y: scrollY, height: scrollHeight },
          keyboardTop: keyboardTopRef.current,
          offset: scrollOffsetRef.current,
          maxOffset: contentHeightRef.current - layoutHeightRef.current,
        });

        if (nextOffset === null) return;

        scrollView.scrollTo({ y: nextOffset, animated: true });
      });
    });
  }, []);

  const handleInputFocus = useCallback(
    (input) => {
      focusedInputRef.current = input;

      // Sem teclado aberto ainda, o evento do teclado fará a centralização —
      // medir agora usaria uma área visível que está prestes a mudar.
      if (keyboardTopRef.current === null) return;

      requestAnimationFrame(centerFocused);
    },
    [centerFocused],
  );

  useEffect(() => {
    const showSubscription = Keyboard.addListener("keyboardDidShow", (event) => {
      keyboardTopRef.current = event.endCoordinates.screenY;
      setKeyboardInset(event.endCoordinates.height);

      // Dois quadros: um para o padding do teclado entrar no layout, outro para
      // a medição já enxergar a rolagem no tamanho novo.
      requestAnimationFrame(() => requestAnimationFrame(centerFocused));
    });

    const hideSubscription = Keyboard.addListener("keyboardDidHide", () => {
      keyboardTopRef.current = null;
      focusedInputRef.current = null;
      setKeyboardInset(0);
    });

    return () => {
      showSubscription.remove();
      hideSubscription.remove();
    };
  }, [centerFocused]);

  return (
    <KeyboardFocusProvider onInputFocus={handleInputFocus}>
      <ScrollView
        ref={scrollViewRef}
        // O container já cuida da posição; deixar o sistema ajustar também
        // faria os dois brigarem pelo mesmo deslocamento.
        automaticallyAdjustKeyboardInsets={false}
        contentContainerStyle={[
          contentContainerStyle,
          { paddingBottom: extraBottomInset + keyboardInset },
        ]}
        keyboardDismissMode={keyboardDismissMode}
        keyboardShouldPersistTaps={keyboardShouldPersistTaps}
        onContentSizeChange={(_width, height) => {
          contentHeightRef.current = height;
        }}
        onLayout={(event) => {
          layoutHeightRef.current = event.nativeEvent.layout.height;
        }}
        onScroll={(event) => {
          scrollOffsetRef.current = event.nativeEvent.contentOffset.y;
          onScroll?.(event);
        }}
        scrollEventThrottle={16}
        {...scrollViewProps}
      >
        {children}
      </ScrollView>
    </KeyboardFocusProvider>
  );
});

export default KeyboardAwareScrollView;
