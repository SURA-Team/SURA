const REAL = { kind: "real" };
const MOCK = { kind: "mock" };

function loadSelector() {
  let selectServiceImplementation;

  jest.isolateModules(() => {
    ({ selectServiceImplementation } = require("../service-mode"));
  });

  return selectServiceImplementation;
}

function selectWith(rawValue) {
  if (rawValue === undefined) {
    delete process.env.EXPO_PUBLIC_USE_MOCKS;
  } else {
    process.env.EXPO_PUBLIC_USE_MOCKS = rawValue;
  }

  return loadSelector()(REAL, MOCK);
}

describe("seleção entre serviço real e mockado", () => {
  const originalValue = process.env.EXPO_PUBLIC_USE_MOCKS;

  afterEach(() => {
    if (originalValue === undefined) {
      delete process.env.EXPO_PUBLIC_USE_MOCKS;
    } else {
      process.env.EXPO_PUBLIC_USE_MOCKS = originalValue;
    }
  });

  it.each(["true", "TRUE", " true ", "1", "yes", "on"])(
    "usa o mock quando EXPO_PUBLIC_USE_MOCKS=%p",
    (rawValue) => {
      expect(selectWith(rawValue)).toBe(MOCK);
    },
  );

  it.each(["false", "0", "no", "off", ""])(
    "usa a implementação real quando EXPO_PUBLIC_USE_MOCKS=%p",
    (rawValue) => {
      expect(selectWith(rawValue)).toBe(REAL);
    },
  );

  it("usa a implementação real quando a variável não está definida", () => {
    expect(selectWith(undefined)).toBe(REAL);
  });

  it("usa a implementação real quando o valor não é reconhecido", () => {
    expect(selectWith("talvez")).toBe(REAL);
  });
});

describe("configuração de latência dos mocks", () => {
  const originalValue = process.env.EXPO_PUBLIC_MOCK_LATENCY_MS;

  function loadLatency(rawValue) {
    if (rawValue === undefined) {
      delete process.env.EXPO_PUBLIC_MOCK_LATENCY_MS;
    } else {
      process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = rawValue;
    }

    let getMockLatencyMs;
    jest.isolateModules(() => {
      ({ getMockLatencyMs } = require("../../config/env"));
    });

    return getMockLatencyMs();
  }

  afterEach(() => {
    if (originalValue === undefined) {
      delete process.env.EXPO_PUBLIC_MOCK_LATENCY_MS;
    } else {
      process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = originalValue;
    }
  });

  it("aplica o padrão quando a variável não está definida", () => {
    expect(loadLatency(undefined)).toBe(250);
  });

  it("aceita zero para respostas imediatas", () => {
    expect(loadLatency("0")).toBe(0);
  });

  it("ignora valores inválidos e negativos", () => {
    expect(loadLatency("abc")).toBe(250);
    expect(loadLatency("-100")).toBe(250);
  });

  it("limita valores excessivos", () => {
    expect(loadLatency("999999")).toBe(10000);
  });
});
