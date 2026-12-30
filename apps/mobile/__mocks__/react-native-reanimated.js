// Substituto do `react-native-reanimated` nos testes (AJUSTE-007): o pacote falha ao
// carregar sem o módulo nativo, e o `mock` que ele traz recria o valor a cada
// desenho. Aqui o valor dura enquanto o componente existe, a animação chega na hora
// ao fim, e mudar o valor desenha de novo, para o estilo animado acompanhar.
const { useReducer, useState } = require("react");
const { Text, View } = require("react-native");

function useSharedValue(initial) {
  const [, redraw] = useReducer((count) => count + 1, 0);
  const [shared] = useState(() => {
    let current = initial;

    return {
      get: () => current,
      set: (next) => {
        const value = typeof next === "function" ? next(current) : next;
        if (Object.is(value, current)) return;
        current = value;
        redraw();
      },
    };
  });

  return shared;
}

module.exports = {
  __esModule: true,
  default: { Text, View },
  interpolateColor: (_value, _input, output) => output[0],
  useAnimatedStyle: (style) => style(),
  useReducedMotion: () => false,
  useSharedValue,
  withTiming: (value) => value,
};
