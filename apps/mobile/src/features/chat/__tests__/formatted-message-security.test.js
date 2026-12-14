// Segurança da exibição da mensagem formatada (SPEC-032, T016; cenário 1.6,
// FR-003, SC-002).
//
// Verificação estática: nenhum arquivo do Chat desenha a mensagem como HTML,
// nem por `WebView` nem por `dangerouslySetInnerHTML`. O leitor de marcação
// (`markdown/index.js`) devolve só texto e links `http` e `https`, conferido
// pelo arquivo de casos comum (T011). A parte deste teste que desenha o balão
// com `<script>`, `javascript:`, `data:` e `<img onerror>` entra com o
// componente `FormattedText` (T024).

const fs = require("fs");
const path = require("path");

// A pasta do Chat, a partir do leitor de marcação, que mora nela.
const CHAT_DIR = path.dirname(path.dirname(require.resolve("../markdown")));
const SOURCE = /\.(js|jsx|ts|tsx)$/;

function sourceFiles(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) return entry.name === "__tests__" ? [] : sourceFiles(full);
    return SOURCE.test(entry.name) ? [full] : [];
  });
}

const files = sourceFiles(CHAT_DIR);

describe("nenhum arquivo do Chat desenha HTML (FR-003, SC-002)", () => {
  it("encontra os arquivos do Chat", () => {
    expect(files.length).toBeGreaterThan(0);
    expect(files.some((file) => file.endsWith(path.join("markdown", "index.js")))).toBe(true);
  });

  it.each(files.map((file) => [path.relative(CHAT_DIR, file), file]))(
    "%s não importa react-native-webview nem usa dangerouslySetInnerHTML",
    (_name, file) => {
      const source = fs.readFileSync(file, "utf8");

      expect(source).not.toMatch(/react-native-webview/);
      expect(source).not.toMatch(/dangerouslySetInnerHTML/);
    },
  );
});
