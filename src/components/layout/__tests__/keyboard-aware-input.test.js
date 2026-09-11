const React = require("react");
const { act, create } = require("react-test-renderer");
const useKeyboardAwareInput = require("@/hooks/useKeyboardAwareInput").default;
const {
  KeyboardFocusProvider,
} = require("@/components/layout/KeyboardAwareScrollView/KeyboardFocusContext");

function renderHook(props, { onInputFocus } = {}) {
  const result = { current: null };

  function Probe(hookProps) {
    result.current = useKeyboardAwareInput(hookProps);
    return null;
  }

  const element = React.createElement(Probe, props);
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
      act(() => result.current.onFocus(event));

      expect(onInputFocus).toHaveBeenCalledTimes(1);
      expect(onFocus).toHaveBeenCalledTimes(1);
      expect(onFocus).toHaveBeenCalledWith(event);
    });

    it("não exige onFocus de quem usa", () => {
      const onInputFocus = jest.fn();
      const result = renderHook({}, { onInputFocus });

      expect(() => act(() => result.current.onFocus({}))).not.toThrow();
      expect(onInputFocus).toHaveBeenCalledTimes(1);
    });

    it("entrega ao container o nó do input, e não o evento", () => {
      const onInputFocus = jest.fn();
      const inputRef = { current: { measureInWindow: jest.fn() } };
      const result = renderHook({ inputRef }, { onInputFocus });

      act(() => result.current.onFocus({}));

      expect(onInputFocus).toHaveBeenCalledWith(inputRef.current);
    });
  });

  describe("fora de um container", () => {
    it("continua chamando o onFocus de quem usa", () => {
      const onFocus = jest.fn();
      const result = renderHook({ onFocus });

      expect(() => act(() => result.current.onFocus({}))).not.toThrow();
      expect(onFocus).toHaveBeenCalledTimes(1);
    });
  });

  describe("ref", () => {
    it("preserva a ref fornecida por quem usa", () => {
      const inputRef = { current: null };
      const result = renderHook({ inputRef });

      expect(result.current.inputRef).toBe(inputRef);
    });

    it("cria uma ref própria quando não recebe uma", () => {
      const result = renderHook({});

      expect(result.current.inputRef).toEqual({ current: null });
    });
  });
});

describe("KeyboardFocusProvider", () => {
  it("deixa de notificar depois de desmontado", () => {
    const onInputFocus = jest.fn();
    let capturedOnFocus;

    function Probe() {
      capturedOnFocus = useKeyboardAwareInput({}).onFocus;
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
