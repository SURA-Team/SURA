const { act, create } = require("react-test-renderer");
const React = require("react");
const useAsyncSuggestions = require("../AutocompleteField/useAsyncSuggestions").default;
const {
  SUGGESTIONS_DEBOUNCE_MS,
} = require("../AutocompleteField/useAsyncSuggestions");

// Monta o hook em um componente vazio e expõe o último valor devolvido, para
// que os testes leiam o estado sem depender de renderização de UI.
function renderHook(initialProps) {
  const result = { current: null };

  function Probe(props) {
    result.current = useAsyncSuggestions(props);
    return null;
  }

  let renderer;
  act(() => {
    renderer = create(React.createElement(Probe, initialProps));
  });

  return {
    result,
    rerender: (props) =>
      act(() => renderer.update(React.createElement(Probe, props))),
    unmount: () => act(() => renderer.unmount()),
  };
}

/** Vence a espera do debounce e deixa as promessas pendentes resolverem. */
async function flushDebounce(extraMs = 0) {
  await act(async () => {
    jest.advanceTimersByTime(SUGGESTIONS_DEBOUNCE_MS + extraMs);
  });
}

beforeEach(() => {
  jest.useFakeTimers();
});

afterEach(() => {
  jest.useRealTimers();
});

describe("useAsyncSuggestions", () => {
  it("não busca enquanto estiver desligado", async () => {
    const onSearch = jest.fn();
    const { result } = renderHook({ query: "ana", enabled: false, onSearch });

    await flushDebounce();

    expect(onSearch).not.toHaveBeenCalled();
    expect(result.current.suggestions).toEqual([]);
    expect(result.current.isSearching).toBe(false);
  });

  describe("debounce", () => {
    it("não consulta antes de a espera vencer", async () => {
      const onSearch = jest.fn().mockResolvedValue([]);
      renderHook({ query: "ana", enabled: true, onSearch });

      await act(async () => {
        jest.advanceTimersByTime(SUGGESTIONS_DEBOUNCE_MS - 1);
      });

      expect(onSearch).not.toHaveBeenCalled();
    });

    it("consulta uma vez só depois de a espera vencer", async () => {
      const onSearch = jest.fn().mockResolvedValue([{ id: "1", name: "Ana" }]);
      const { result } = renderHook({ query: "ana", enabled: true, onSearch });

      await flushDebounce();

      expect(onSearch).toHaveBeenCalledTimes(1);
      expect(onSearch).toHaveBeenCalledWith("ana");
      expect(result.current.suggestions).toEqual([{ id: "1", name: "Ana" }]);
      expect(result.current.isSearching).toBe(false);
    });

    it("não consulta a cada tecla: só o texto final vira consulta", async () => {
      const onSearch = jest.fn().mockResolvedValue([]);
      const { rerender } = renderHook({ query: "a", enabled: true, onSearch });

      rerender({ query: "an", enabled: true, onSearch });
      rerender({ query: "ana", enabled: true, onSearch });
      await flushDebounce();

      expect(onSearch).toHaveBeenCalledTimes(1);
      expect(onSearch).toHaveBeenCalledWith("ana");
    });

    it("anuncia a busca em andamento desde a primeira tecla", async () => {
      const onSearch = jest.fn().mockResolvedValue([]);
      const { result } = renderHook({ query: "a", enabled: true, onSearch });

      expect(result.current.isSearching).toBe(true);

      await flushDebounce();
      expect(result.current.isSearching).toBe(false);
    });
  });

  describe("condição de corrida", () => {
    it("descarta a resposta antiga que chega depois da recente", async () => {
      let resolveSlow;
      const onSearch = jest
        .fn()
        .mockImplementationOnce(
          () => new Promise((resolve) => { resolveSlow = resolve; }),
        )
        .mockResolvedValueOnce([{ id: "2", name: "recente" }]);

      const { result, rerender } = renderHook({
        query: "a",
        enabled: true,
        onSearch,
      });

      // A primeira consulta sai e fica pendurada.
      await flushDebounce();
      expect(onSearch).toHaveBeenCalledTimes(1);

      // O texto muda e a segunda consulta sai e responde.
      rerender({ query: "ab", enabled: true, onSearch });
      await flushDebounce();

      expect(result.current.suggestions).toEqual([
        { id: "2", name: "recente" },
      ]);

      // A antiga só agora responde: não pode sobrescrever.
      await act(async () => {
        resolveSlow([{ id: "1", name: "antiga" }]);
      });

      expect(result.current.suggestions).toEqual([
        { id: "2", name: "recente" },
      ]);
    });

    it("descarta uma falha antiga que chega depois de um sucesso recente", async () => {
      let rejectSlow;
      const onSearch = jest
        .fn()
        .mockImplementationOnce(
          () => new Promise((_resolve, reject) => { rejectSlow = reject; }),
        )
        .mockResolvedValueOnce([{ id: "2", name: "recente" }]);

      const { result, rerender } = renderHook({
        query: "a",
        enabled: true,
        onSearch,
      });
      await flushDebounce();

      rerender({ query: "ab", enabled: true, onSearch });
      await flushDebounce();

      await act(async () => {
        rejectSlow(new Error("falhou tarde"));
      });

      expect(result.current.hasFailed).toBe(false);
      expect(result.current.suggestions).toEqual([
        { id: "2", name: "recente" },
      ]);
    });
  });

  describe("limpeza", () => {
    it("não atualiza estado depois de desmontar", async () => {
      let resolveSearch;
      const onSearch = jest.fn(
        () => new Promise((resolve) => { resolveSearch = resolve; }),
      );
      const errorSpy = jest.spyOn(console, "error").mockImplementation(() => {});

      const { unmount } = renderHook({ query: "a", enabled: true, onSearch });
      await flushDebounce();

      unmount();

      await act(async () => {
        resolveSearch([{ id: "1", name: "tarde demais" }]);
      });

      expect(errorSpy).not.toHaveBeenCalled();
      errorSpy.mockRestore();
    });

    it("cancela a consulta que ainda não saiu quando desmonta", async () => {
      const onSearch = jest.fn().mockResolvedValue([]);
      const { unmount } = renderHook({ query: "a", enabled: true, onSearch });

      unmount();
      await flushDebounce();

      expect(onSearch).not.toHaveBeenCalled();
    });
  });

  describe("estados de resultado", () => {
    it("entrega lista vazia quando nada é encontrado", async () => {
      const onSearch = jest.fn().mockResolvedValue([]);
      const { result } = renderHook({ query: "zzz", enabled: true, onSearch });

      await flushDebounce();

      expect(result.current.suggestions).toEqual([]);
      expect(result.current.hasFailed).toBe(false);
    });

    it("marca falha quando a consulta rejeita", async () => {
      const onSearch = jest.fn().mockRejectedValue(new Error("sem rede"));
      const { result } = renderHook({ query: "ana", enabled: true, onSearch });

      await flushDebounce();

      expect(result.current.hasFailed).toBe(true);
      expect(result.current.suggestions).toEqual([]);
      expect(result.current.isSearching).toBe(false);
    });

    it("refaz a consulta ao tentar de novo", async () => {
      const onSearch = jest
        .fn()
        .mockRejectedValueOnce(new Error("sem rede"))
        .mockResolvedValueOnce([{ id: "1", name: "Ana" }]);

      const { result } = renderHook({ query: "ana", enabled: true, onSearch });
      await flushDebounce();
      expect(result.current.hasFailed).toBe(true);

      act(() => result.current.retry());
      await flushDebounce();

      expect(onSearch).toHaveBeenCalledTimes(2);
      expect(result.current.hasFailed).toBe(false);
      expect(result.current.suggestions).toEqual([{ id: "1", name: "Ana" }]);
    });

    it("trata resposta fora do formato como lista vazia", async () => {
      const onSearch = jest.fn().mockResolvedValue(undefined);
      const { result } = renderHook({ query: "ana", enabled: true, onSearch });

      await flushDebounce();

      expect(result.current.suggestions).toEqual([]);
    });

    it("zera o estado quando é desligado", async () => {
      const onSearch = jest.fn().mockResolvedValue([{ id: "1", name: "Ana" }]);
      const { result, rerender } = renderHook({
        query: "ana",
        enabled: true,
        onSearch,
      });
      await flushDebounce();
      expect(result.current.suggestions).toHaveLength(1);

      rerender({ query: "ana", enabled: false, onSearch });

      expect(result.current.suggestions).toEqual([]);
      expect(result.current.isSearching).toBe(false);
    });
  });
});
