// No navegador, os campos de texto se comportam como no celular: o que não cabe termina
// com "…", e o campo de várias linhas nasce com duas e cresce com o texto (AJUSTE-033).
const React = require("react");
const { Platform, StyleSheet, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");

const NATIVE_PLATFORM = Platform.OS;

let components;
let renderer;

// Os estilos leem a plataforma ao carregar: a troca vem antes dos `require`.
beforeAll(() => {
  Platform.OS = "web";
  components = {
    AutocompleteField: require("@/components/ui/AutocompleteField").default,
    FormField: require("@/features/auth/components/FormField").default,
    SearchField: require("@/components/ui/SearchField").default,
    TextField: require("@/components/ui/TextField").default,
  };
});

afterAll(() => {
  Platform.OS = NATIVE_PLATFORM;
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

/** Estilo do campo de digitação, já com o que a peça passou. */
function inputStyle(element) {
  act(() => {
    renderer = create(element);
  });

  return StyleSheet.flatten(renderer.root.findByType(TextInput).props.style);
}

describe("campos de texto no navegador", () => {
  it.each(["AutocompleteField", "FormField", "SearchField", "TextField"])(
    "%s termina com reticências o texto que não cabe",
    (name) => {
      const Field = components[name];
      const props = {
        label: "Título",
        onChangeText: () => {},
        onQueryChange: () => {},
        onSelect: () => {},
        placeholder: "Ex.: Conferir o estoque de xampu e sabonete",
        query: "",
        value: "",
      };

      expect(inputStyle(<Field {...props} />)).toMatchObject({ textOverflow: "ellipsis" });
    },
  );

  it("o campo de várias linhas não guarda a altura fixa e cresce até seis linhas", () => {
    const { TextField } = components;

    expect(
      inputStyle(<TextField appearance="frame" label="Motivo" multiline value="" />),
    ).toMatchObject({ height: "auto", minHeight: 74, maxHeight: 166, fieldSizing: "content" });
  });
});
