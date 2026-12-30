/* global __dirname */
// Carrega um arquivo do app compilado com o React Compiler, como no celular. O Jest não o
// aplica, e o que ele guarda de um desenho da tela para o outro só aparece assim. Fica fora de
// `__tests__/` para o Jest não o tratar como teste.
const path = require("path");
const { transformFileSync } = require("@babel/core");

const SRC = path.resolve(__dirname, "..");

/** `{ code, exports }` do arquivo; `file` é o caminho a partir de `src/`. */
module.exports = function loadCompiled(file) {
  const filename = path.join(SRC, file);
  const { code } = transformFileSync(filename, {
    cwd: path.dirname(SRC),
    caller: { name: "metro", platform: "android", supportsReactCompiler: true },
  });
  const requireFromFile = (id) =>
    require(id.startsWith(".") ? path.resolve(path.dirname(filename), id) : id);
  const compiled = { exports: {} };
  new Function("require", "module", "exports", code)(requireFromFile, compiled, compiled.exports);

  return { code, exports: compiled.exports };
};
