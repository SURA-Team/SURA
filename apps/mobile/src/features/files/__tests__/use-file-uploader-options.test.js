process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

// O foco da tela é controlado pelo teste: cada chamada de `focus()` roda de novo
// o efeito registrado, como o Expo Router faz ao voltar para a tela.
const mockFocus = { effect: null, cleanup: null };
jest.mock("expo-router", () => ({
  useFocusEffect: (effect) => {
    mockFocus.effect = effect;
    require("react").useEffect(() => {
      mockFocus.cleanup = effect();
      return () => mockFocus.cleanup?.();
    }, [effect]);
  },
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const filesService = require("@/services/files/files-service");
const useFileUploaderOptions = require("@/features/files/useFileUploaderOptions").default;

function page(items) {
  return { items, pagination: { page: 1, pageSize: 100, totalItems: items.length, totalPages: 1 } };
}

describe("useFileUploaderOptions", () => {
  afterEach(() => jest.restoreAllMocks());

  it("recarrega as opções quando a tela volta a ter foco, depois de um envio (US5-c2, ARQ 01.33)", async () => {
    const spy = jest
      .spyOn(filesService, "getFileUploaderOptions")
      .mockResolvedValueOnce(page([]))
      .mockResolvedValueOnce(page([{ id: "user-1", name: "Ana Souza" }]));
    let options = null;
    function Probe() {
      options = useFileUploaderOptions(null);
      return null;
    }

    let renderer;
    await act(async () => {
      renderer = create(React.createElement(Probe));
    });
    expect(options).toEqual([]);

    // A pessoa envia o primeiro arquivo e volta para a lista.
    await act(async () => {
      mockFocus.cleanup?.();
      mockFocus.cleanup = mockFocus.effect();
    });

    expect(spy).toHaveBeenCalledTimes(2);
    expect(options).toEqual([{ value: "user-1", label: "Ana Souza" }]);
    act(() => renderer.unmount());
  });
});
