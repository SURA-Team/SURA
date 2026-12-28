// Substituto do `react-native-gesture-handler` nos testes (AJUSTE-007). O gesto só
// guarda o que a tela pediu: em `config`, as opções; em `handlers`, as funções, que
// o teste chama no lugar do dedo.
const { View } = require("react-native");

function buildGesture() {
  const gesture = new Proxy(
    { config: {}, handlers: {} },
    {
      get(target, name) {
        if (name in target || typeof name === "symbol") return target[name];

        return (value) => {
          const kept = typeof value === "function" ? target.handlers : target.config;
          kept[name] = value;

          return gesture;
        };
      },
    },
  );

  return gesture;
}

module.exports = {
  Gesture: {
    Pan: buildGesture,
    Race: (...gestures) => ({ gestures }),
    Tap: buildGesture,
  },
  GestureDetector: ({ children }) => children,
  GestureHandlerRootView: View,
};
