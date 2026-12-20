import { forwardRef } from "react";
import { FlatList } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";

// Fora do componente para ser sempre a mesma função: a lista recria a rolagem
// quando `renderScrollComponent` muda.
function renderKeyboardAwareScroll(scrollProps) {
  return <KeyboardAwareScrollView {...scrollProps} />;
}

/**
 * `FlatList` com a mesma centralização do campo focado que o
 * `KeyboardAwareScrollView` dá às telas de formulário.
 *
 * Existe porque uma lista longa não pode ir dentro do container: aninhar uma
 * lista virtualizada numa rolagem do mesmo eixo desliga a virtualização. Aqui é
 * o contrário — o container vira a própria rolagem da lista.
 *
 * Aceita as props da `FlatList` e também `extraBottomInset`, que chega ao
 * container. Use-a em vez de `paddingBottom` no `contentContainerStyle`: o
 * container soma o teclado a esse valor e substituiria o padding.
 */
const KeyboardAwareFlatList = forwardRef(function KeyboardAwareFlatList(
  props,
  ref,
) {
  return (
    <FlatList
      keyboardDismissMode="on-drag"
      keyboardShouldPersistTaps="handled"
      ref={ref}
      {...props}
      renderScrollComponent={renderKeyboardAwareScroll}
    />
  );
});

export default KeyboardAwareFlatList;
