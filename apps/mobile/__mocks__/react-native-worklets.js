// Substituto do `react-native-worklets` nos testes: o pacote falha ao carregar sem
// o módulo nativo. No Jest há uma thread só, e a função roda na hora.
module.exports = {
  scheduleOnRN: (callback, ...args) => callback(...args),
};
