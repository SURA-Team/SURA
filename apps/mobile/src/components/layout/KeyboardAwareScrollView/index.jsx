import { forwardRef, useCallback, useEffect, useImperativeHandle, useRef, useState } from "react";
import { Keyboard, Platform, ScrollView } from "react-native";
import { KeyboardFocusProvider } from "./KeyboardFocusContext";
import centerFocusedInput from "./center-focused-input";

// Prazo para centralizar quando a rolagem não muda de tamanho ao teclado abrir e
// nenhum evento de layout chega. Curto o bastante para não parecer atraso.
const SETTLE_FALLBACK_MS = 120;
// Prazo quando o conteúdo ainda vai crescer com o espaço do teclado. Num
// aparelho lento, o crescimento chega depois dos 120 ms, e centralizar antes
// dele esbarra no limite de rolagem antigo: o campo fica atrás da barra fixa.
const CONTENT_GROWTH_FALLBACK_MS = 600;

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
 *
 * O teclado avisa todas as telas montadas, e não só a que está na frente. Quando ele abre
 * por um campo de outra tela ou de um painel, a rolagem daqui fica onde estava.
 */
const KeyboardAwareScrollView = forwardRef(function KeyboardAwareScrollView(
  {
    children,
    contentContainerStyle,
    extraBottomInset = 0,
    keyboardDismissMode = "on-drag",
    keyboardShouldPersistTaps = "handled",
    onContentSizeChange,
    onLayout,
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
  // Verdadeiro entre o teclado avisar que abriu e o conteúdo terminar de se
  // acomodar ao espaço que sobrou.
  const isSettlingKeyboardRef = useRef(false);
  const settleTimeoutRef = useRef(null);
  // Verdadeiro entre o espaço do teclado mudar e o conteúdo avisar que cresceu.
  // Até lá, o limite de rolagem é o antigo, e nem o `onLayout` da rolagem
  // encolhida pode disparar a centralização.
  const isAwaitingContentSizeRef = useRef(false);
  const keyboardInsetRef = useRef(0);
  const [keyboardInset, setKeyboardInset] = useState(0);

  useImperativeHandle(ref, () => scrollViewRef.current, []);

  const centerFocused = useCallback(() => {
    const input = focusedInputRef.current;
    const scrollView = scrollViewRef.current;
    if (!input?.measureInWindow || !scrollView?.measureInWindow) return;
    // O campo anotado perdeu o foco: o teclado abriu por um campo de fora daqui.
    if (input.isFocused?.() === false) return;

    input.measureInWindow((_x, inputY, _inputWidth, inputHeight) => {
      scrollView.measureInWindow((_scrollX, scrollY, _scrollWidth, scrollHeight) => {
        const nextOffset = centerFocusedInput({
          input: { y: inputY, height: inputHeight },
          scroll: { y: scrollY, height: scrollHeight },
          keyboardTop: keyboardTopRef.current,
          offset: scrollOffsetRef.current,
          // A altura medida agora, e não a do último `onLayout`: no Android o
          // evento de layout da rolagem encolhida pelo teclado pode chegar
          // depois desta medição, e a altura antiga (sem teclado) grampeava o
          // deslocamento antes do centro, deixando o campo atrás da barra fixa
          // do rodapé (SPEC-017, FR-013).
          maxOffset: contentHeightRef.current - scrollHeight,
        });

        if (nextOffset === null) return;

        scrollView.scrollTo({ y: nextOffset, animated: true });
        // O evento de rolagem é limitado a um a cada 16 ms e só chega depois da
        // animação andar. Anotar o destino agora faz a próxima centralização
        // partir do lugar certo quando o foco muda de campo antes disso.
        scrollOffsetRef.current = nextOffset;
      });
    });
  }, []);

  /**
   * Centraliza assim que a rolagem terminar de se acomodar ao teclado.
   *
   * Acontece uma vez só por abertura de teclado. Repetir não seria inofensivo: a
   * rolagem é animada, então uma segunda medição feita no meio do caminho veria
   * o campo ainda no lugar antigo e mandaria rolar de novo, somando o mesmo
   * deslocamento duas vezes.
   *
   * Depois que o teclado assenta, o conteúdo ainda muda de tamanho por outros
   * motivos — a lista do autocomplete abrindo, por exemplo — e centralizar ali
   * faria a tela pular a cada resultado de busca.
   */
  const centerAfterKeyboardSettles = useCallback(({ force = false } = {}) => {
    if (!isSettlingKeyboardRef.current) return;
    // O prazo de segurança força: se o conteúdo não crescer, centraliza mesmo
    // assim, com o limite que houver.
    if (isAwaitingContentSizeRef.current && !force) return;

    isSettlingKeyboardRef.current = false;
    clearTimeout(settleTimeoutRef.current);
    centerFocused();
  }, [centerFocused]);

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
      const nextInset = event.endCoordinates.height;
      // Com o mesmo espaço (o teclado avisa de novo ao trocar de campo), o
      // conteúdo não muda de tamanho e nenhum evento de conteúdo vai chegar.
      const contentWillGrow = nextInset !== keyboardInsetRef.current;
      keyboardInsetRef.current = nextInset;
      isAwaitingContentSizeRef.current = contentWillGrow;
      setKeyboardInset(nextInset);

      // O conteúdo ainda vai crescer com o padding do teclado, e só depois disso
      // há para onde rolar. Medir antes disso encontra o limite de rolagem
      // antigo, o deslocamento é grampeado e nada acontece — era o que fazia a
      // centralização funcionar uma vez sim, outra não.
      //
      // Por isso quem dispara é o próximo evento de layout, e não um número fixo
      // de quadros. O prazo abaixo é a rede de segurança para quando a rolagem
      // não muda de tamanho e evento nenhum chega.
      isSettlingKeyboardRef.current = true;
      clearTimeout(settleTimeoutRef.current);
      settleTimeoutRef.current = setTimeout(
        () => centerAfterKeyboardSettles({ force: true }),
        contentWillGrow ? CONTENT_GROWTH_FALLBACK_MS : SETTLE_FALLBACK_MS,
      );
    });

    const hideSubscription = Keyboard.addListener("keyboardDidHide", () => {
      keyboardTopRef.current = null;
      isSettlingKeyboardRef.current = false;
      isAwaitingContentSizeRef.current = false;
      keyboardInsetRef.current = 0;
      clearTimeout(settleTimeoutRef.current);
      setKeyboardInset(0);

      // O campo focado continua anotado de propósito. Fechar o teclado não tira
      // o foco do input no Android, então tocar nele de novo não dispara um novo
      // `onFocus` — e sem a anotação não haveria o que centralizar quando o
      // teclado voltasse. Uma anotação velha não atrapalha: o teclado só reabre
      // por causa de um foco. Um foco em outro campo daqui sobrescreve esta, e um
      // foco fora daqui deixa este campo sem foco, e nada se move.
    });

    return () => {
      showSubscription.remove();
      hideSubscription.remove();
      // Sem isto o prazo poderia disparar depois da tela sair.
      clearTimeout(settleTimeoutRef.current);
    };
  }, [centerAfterKeyboardSettles]);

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
        // No navegador, "on-drag" tira o foco do campo em qualquer rolagem, até na que
        // ele mesmo faz quando o conteúdo encolhe, e a digitação para no meio.
        keyboardDismissMode={Platform.OS === "web" ? "none" : keyboardDismissMode}
        keyboardShouldPersistTaps={keyboardShouldPersistTaps}
        scrollEventThrottle={16}
        {...scrollViewProps}
        // Os três handlers vêm depois do espalhamento e chamam também os de
        // quem usa. Uma `FlatList` sempre manda os seus — é assim que ela
        // virtualiza —, e se substituíssem estes a centralização pararia sem
        // aviso.
        onContentSizeChange={(width, height) => {
          contentHeightRef.current = height;
          isAwaitingContentSizeRef.current = false;
          onContentSizeChange?.(width, height);
          centerAfterKeyboardSettles();
        }}
        onLayout={(event) => {
          // No Android a própria rolagem encolhe para caber acima do teclado. Com
          // a altura do teclado mudando, a centralização espera o conteúdo crescer
          // (`onContentSizeChange`) e este evento não a dispara; com a mesma
          // altura, ele revela o espaço novo.
          onLayout?.(event);
          centerAfterKeyboardSettles();
        }}
        onScroll={(event) => {
          scrollOffsetRef.current = event.nativeEvent.contentOffset.y;
          onScroll?.(event);
        }}
      >
        {children}
      </ScrollView>
    </KeyboardFocusProvider>
  );
});

export default KeyboardAwareScrollView;
