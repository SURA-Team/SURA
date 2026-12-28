// Acompanhamento do resultado da verificação, um por arquivo (SPEC-001, T051 e
// T058): a consulta para ao sair da tela, o 403 mantém ARQ 01.19 e para de
// consultar (plano, M1), e o 404 leva a ARQ 01.30.
const mockGetFile = jest.fn();

jest.mock("@/services/files/files-service", () => ({
  ...jest.requireActual("@/services/files/files-service"),
  getFile: (...args) => mockGetFile(...args),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const {
  default: useFileVerification,
  FILE_STATUS_POLL_MS,
  FILE_UNAVAILABLE,
} = require("../useFileVerification");

const context = { roles: [] };
const results = {};
let renderer = null;

function report(fileId, result) {
  results[fileId] = result;
}

// Um componente por arquivo, como cada item do envio.
function Probe({ fileId }) {
  report(fileId, useFileVerification(fileId, context));
  return null;
}

async function render(fileIds) {
  await act(async () => {
    renderer = create(
      React.createElement(
        React.Fragment,
        null,
        fileIds.map((fileId) => React.createElement(Probe, { key: fileId, fileId })),
      ),
    );
  });
}

async function poll(times = 1) {
  for (let round = 0; round < times; round += 1) {
    await act(async () => {
      jest.advanceTimersByTime(FILE_STATUS_POLL_MS);
    });
  }
}

function apiError(code) {
  return Object.assign(new Error(code), { code });
}

function callsFor(fileId) {
  return mockGetFile.mock.calls.filter(([id]) => id === fileId).length;
}

beforeEach(() => {
  jest.useFakeTimers();
  mockGetFile.mockReset();
  for (const key of Object.keys(results)) delete results[key];
});

afterEach(async () => {
  if (renderer) {
    await act(async () => renderer.unmount());
    renderer = null;
  }
  jest.useRealTimers();
});

describe("useFileVerification", () => {
  it("acompanha cada arquivo com a própria consulta, até o resultado de cada um", async () => {
    mockGetFile.mockImplementation(async (fileId) => ({
      id: fileId,
      status: fileId === "f-1" ? "released" : "quarantined",
    }));
    await render(["f-1", "f-2"]);

    expect(results["f-1"]).toEqual({ status: "quarantined", isUnconfirmed: false });
    expect(mockGetFile).not.toHaveBeenCalled();

    await poll();
    expect(callsFor("f-1")).toBe(1);
    expect(callsFor("f-2")).toBe(1);
    expect(results["f-1"]).toEqual({ status: "released", isUnconfirmed: false });
    expect(results["f-2"]).toEqual({ status: "quarantined", isUnconfirmed: false });

    await poll(2);
    // O liberado não é consultado de novo; o outro segue, uma vez por rodada.
    expect(callsFor("f-1")).toBe(1);
    expect(callsFor("f-2")).toBe(3);
  });

  it("para de consultar quando a tela sai", async () => {
    mockGetFile.mockResolvedValue({ id: "f-1", status: "quarantined" });
    await render(["f-1"]);
    await poll();
    expect(mockGetFile).toHaveBeenCalledTimes(1);

    await act(async () => renderer.unmount());
    renderer = null;
    await act(async () => {
      jest.advanceTimersByTime(FILE_STATUS_POLL_MS * 5);
    });

    expect(mockGetFile).toHaveBeenCalledTimes(1);
  });

  it("sem permissão de leitura (403), mantém em verificação e para de consultar (M1)", async () => {
    mockGetFile.mockRejectedValue(apiError("FORBIDDEN"));
    await render(["f-1"]);
    await poll(3);

    expect(mockGetFile).toHaveBeenCalledTimes(1);
    expect(results["f-1"]).toEqual({ status: "quarantined", isUnconfirmed: false });
  });

  it("arquivo não encontrado (404) fica indisponível e para de consultar (ARQ 01.30)", async () => {
    mockGetFile.mockRejectedValue(apiError("FILE_NOT_FOUND"));
    await render(["f-1"]);
    await poll(3);

    expect(mockGetFile).toHaveBeenCalledTimes(1);
    expect(results["f-1"]).toEqual({ status: FILE_UNAVAILABLE, isUnconfirmed: false });
  });

  it("falha passageira mantém a situação e tenta de novo na rodada seguinte", async () => {
    mockGetFile
      .mockRejectedValueOnce(apiError("NETWORK_ERROR"))
      .mockResolvedValueOnce({ id: "f-1", status: "removed" });
    await render(["f-1"]);

    await poll();
    expect(results["f-1"]).toEqual({ status: "quarantined", isUnconfirmed: false });

    await poll();
    expect(results["f-1"]).toEqual({ status: "removed", isUnconfirmed: false });
    expect(mockGetFile).toHaveBeenCalledTimes(2);
  });
});
