// Necessario para o babel-jest usado pelo preset jest-expo. O Metro ja aplica o
// mesmo preset por padrao, entao o bundle do aplicativo nao muda.
module.exports = function babelConfig(api) {
  api.cache(true);

  return {
    presets: ["babel-preset-expo"],
  };
};
