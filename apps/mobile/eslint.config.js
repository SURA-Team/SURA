// https://docs.expo.dev/guides/using-eslint/
const { defineConfig } = require("eslint/config");
const expoConfig = require("eslint-config-expo/flat");

module.exports = defineConfig([
  expoConfig,
  {
    // `example/` é um diretório local ignorado pelo git e não faz parte do app.
    ignores: ["dist/*", "example/*"],
  },
  {
    // Todo campo de texto do app centraliza acima do teclado, e quem garante
    // isso são os componentes de input, que avisam o container do foco. Um
    // `TextInput` cru ficaria de fora do padrão sem ninguém perceber.
    files: ["src/**/*.{js,jsx}"],
    ignores: [
      "src/components/ui/TextField/index.jsx",
      "src/components/ui/SearchField/index.jsx",
      "src/components/ui/AutocompleteField/index.jsx",
      "src/components/ui/DateField/index.jsx",
      "src/features/auth/components/FormField/index.jsx",
      "src/features/auth/components/ResetCodeInput/index.jsx",
      // O campo de escrever do Chat fica fixo no rodapé da conversa, fora de
      // uma rolagem, e sobe com o teclado por conta própria (SPEC-024).
      "src/features/chat/components/Composer/index.jsx",
      // A legenda da prévia do anexo, fixa na base da tela cheia escura, sobe
      // com o teclado pelo `KeyboardAvoidingView` da própria prévia (SPEC-029).
      "src/features/chat/components/AttachmentPreview/index.jsx",
    ],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: [
            {
              name: "react-native",
              importNames: ["TextInput"],
              message:
                "Use TextField, SearchField ou AutocompleteField. Se nenhum servir, crie um componente em src/components/ui que chame useKeyboardAwareInput e inclua-o na lista de exceções do eslint.config.js.",
            },
          ],
        },
      ],
    },
  },
  {
    files: ["**/__tests__/**/*.js", "**/*.test.js"],
    languageOptions: {
      globals: {
        afterAll: "readonly",
        afterEach: "readonly",
        beforeAll: "readonly",
        beforeEach: "readonly",
        describe: "readonly",
        expect: "readonly",
        it: "readonly",
        jest: "readonly",
        test: "readonly",
      },
    },
  },
]);
