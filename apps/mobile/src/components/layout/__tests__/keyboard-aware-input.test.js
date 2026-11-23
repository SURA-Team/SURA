const React = require("react");
const { act, create } = require("react-test-renderer");
const {
  default: useKeyboardAwareInput,
  OUTSIDE_CONTAINER_WARNING,
} = require("@/hooks/useKeyboardAwareInput");
const {
  KeyboardFocusProvider,
} = require("@/components/layout/KeyboardAwareScrollView/KeyboardFocusContext");

function renderHook({ inputRef = { current: null }, onFocus } = {}, { onInputFocus } = {}) {
  const result = { current: null };

  function Probe(hookProps) {
    result.current = useKeyboardAwareInput(hookProps.inputRef, hookProps.onFocus);
    return null;
  }

  const element = React.createElement(Probe, { inputRef, onFocus });
  const tree = onInputFocus
    ? React.createElement(KeyboardFocusProvider, { onInputFocus }, element)
    : element;

  act(() => {
    create(tree);
  });

  return result;
}

describe("useKeyboardAwareInput", () => {
  describe("composição do onFocus", () => {
    it("avisa o container e ainda chama o onFocus de quem usa", () => {
      const onInputFocus = jest.fn();
      const onFocus = jest.fn();
      const result = renderHook({ onFocus }, { onInputFocus });

      const event = { nativeEvent: {} };
      act(() => result.current(event));

      expect(onInputFocus).toHaveBeenCalledTimes(1);
      expect(onFocus).toHaveBeenCalledTimes(1);
      expect(onFocus).toHaveBeenCalledWith(event);
    });

    it("não exige onFocus de quem usa", () => {
      const onInputFocus = jest.fn();
      const result = renderHook({}, { onInputFocus });

      expect(() => act(() => result.current({}))).not.toThrow();
      expect(onInputFocus).toHaveBeenCalledTimes(1);
    });

    it("entrega ao container o nó do input, e não o evento", () => {
      const onInputFocus = jest.fn();
      const inputRef = { current: { measureInWindow: jest.fn() } };
      const result = renderHook({ inputRef }, { onInputFocus });

      act(() => result.current({}));

      expect(onInputFocus).toHaveBeenCalledWith(inputRef.current);
    });
  });

  describe("fora de um container", () => {
    let warn;

    beforeEach(() => {
      warn = jest.spyOn(console, "warn").mockImplementation(() => {});
    });

    afterEach(() => {
      warn.mockRestore();
    });

    it("continua chamando o onFocus de quem usa", () => {
      const onFocus = jest.fn();
      const result = renderHook({ onFocus });

      expect(() => act(() => result.current({}))).not.toThrow();
      expect(onFocus).toHaveBeenCalledTimes(1);
    });

    // Esquecer o container já passou despercebido uma vez: a tela funciona e
    // só o teclado denuncia, em aparelho.
    it("avisa em desenvolvimento, uma vez por campo", () => {
      const result = renderHook();

      act(() => result.current({}));
      act(() => result.current({}));

      expect(warn).toHaveBeenCalledTimes(1);
      expect(warn).toHaveBeenCalledWith(OUTSIDE_CONTAINER_WARNING);
    });

    it("não avisa dentro de um container", () => {
      const result = renderHook({}, { onInputFocus: jest.fn() });

      act(() => result.current({}));

      expect(warn).not.toHaveBeenCalled();
    });
  });
});

describe("KeyboardFocusProvider", () => {
  it("deixa de notificar depois de desmontado", () => {
    const onInputFocus = jest.fn();
    let capturedOnFocus;

    function Probe() {
      capturedOnFocus = useKeyboardAwareInput({ current: null });
      return null;
    }

    let renderer;
    act(() => {
      renderer = create(
        React.createElement(
          KeyboardFocusProvider,
          { onInputFocus },
          React.createElement(Probe),
        ),
      );
    });

    act(() => renderer.unmount());
    // A referência capturada ainda existe; chamá-la não pode explodir nem
    // atualizar nada.
    expect(() => capturedOnFocus({})).not.toThrow();
  });
});
