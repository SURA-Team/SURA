// Gravação de áudio (SPEC-029, T042): a gravação para sozinha aos 5 minutos e
// deixa enviar ou descartar (cenário 3.3; CHAT 29.11); cancelar não envia
// nada (cenário 3.4); o microfone negado mostra o aviso com o caminho para
// conceder (cenário 3.5; CHAT 29.13).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Linking, Text } = require("react-native");
const { AttachPermissionModal } = require("@/features/chat/components/AttachMenu");
const { createVoiceRecorderController, VOICE_RECORDER_STATUS } = require("@/features/chat/voice-recorder-model");
const { RECORDING_LIMIT_NOTICE } = require("@/features/chat/attachment-model");

function setup({ granted = true } = {}) {
  let now = 1_000_000;
  const recorder = {
    prepare: jest.fn(async () => undefined),
    record: jest.fn(),
    stop: jest.fn(async () => undefined),
    uri: jest.fn(() => "file:///cache/gravacao.m4a"),
  };
  const controller = createVoiceRecorderController({
    requestPermission: jest.fn(async () => ({ granted })),
    recorder,
    now: () => now,
  });

  return {
    controller,
    recorder,
    advance(ms) {
      now += ms;
      jest.advanceTimersByTime(ms);
    },
  };
}

async function settle() {
  for (let round = 0; round < 5; round += 1) await Promise.resolve();
}

beforeEach(() => jest.useFakeTimers());
afterEach(() => jest.useRealTimers());

describe("Gravação com limite de 5 minutos (cenário 3.3)", () => {
  it("para sozinha em 5:00 e deixa enviar a gravação, com a duração", async () => {
    const { controller, recorder, advance } = setup();

    await controller.start();
    expect(controller.getState().status).toBe(VOICE_RECORDER_STATUS.RECORDING);
    expect(recorder.record).toHaveBeenCalledTimes(1);

    advance(299_000);
    expect(controller.getState().status).toBe(VOICE_RECORDER_STATUS.RECORDING);
    advance(1_000);
    await settle();

    expect(recorder.stop).toHaveBeenCalledTimes(1);
    expect(controller.getState()).toMatchObject({
      status: VOICE_RECORDER_STATUS.RECORDED,
      limitReached: true,
      recording: { uri: "file:///cache/gravacao.m4a", contentType: "audio/mp4", durationSeconds: 300 },
    });
    expect(RECORDING_LIMIT_NOTICE).toBe("A gravação parou em 5:00, o limite do Chat.");

    const recording = controller.take();
    expect(recording).toMatchObject({ durationSeconds: 300, contentType: "audio/mp4" });
    expect(controller.getState().status).toBe(VOICE_RECORDER_STATUS.IDLE);
  });

  it("deixa descartar a gravação pronta, sem nada para enviar", async () => {
    const { controller, advance } = setup();

    await controller.start();
    advance(42_000);
    await controller.stop();
    expect(controller.getState()).toMatchObject({
      status: VOICE_RECORDER_STATUS.RECORDED,
      limitReached: false,
      recording: { durationSeconds: 42 },
    });

    controller.discard();
    expect(controller.getState()).toMatchObject({ status: VOICE_RECORDER_STATUS.IDLE, recording: null });
    expect(controller.take()).toBeNull();
  });
});

describe("Cancelar a gravação (cenário 3.4)", () => {
  it("para o gravador e não deixa nada para enviar", async () => {
    const { controller, recorder, advance } = setup();

    await controller.start();
    advance(10_000);
    await controller.cancel();

    expect(recorder.stop).toHaveBeenCalledTimes(1);
    expect(controller.getState()).toMatchObject({ status: VOICE_RECORDER_STATUS.IDLE, recording: null });
    expect(controller.take()).toBeNull();

    // O limite de 5 minutos não dispara depois do cancelar.
    advance(300_000);
    await settle();
    expect(controller.getState().status).toBe(VOICE_RECORDER_STATUS.IDLE);
  });
});

describe("Microfone negado (cenário 3.5)", () => {
  it("não grava e mostra o aviso com o caminho para conceder (CHAT 29.13)", async () => {
    const { controller, recorder } = setup({ granted: false });

    await controller.start();
    expect(recorder.record).not.toHaveBeenCalled();
    expect(controller.getState().status).toBe(VOICE_RECORDER_STATUS.DENIED);

    const openSettings = jest.spyOn(Linking, "openSettings").mockResolvedValue(undefined);
    const onClose = jest.fn();
    let tree;
    act(() => {
      tree = create(React.createElement(AttachPermissionModal, { kind: "microphone", onClose }));
    });
    const texts = tree.root.findAllByType(Text).map((node) => [].concat(node.props.children).join(""));
    expect(texts).toEqual(
      expect.arrayContaining([
        "Permita o acesso ao microfone",
        "Para gravar áudio, libere o microfone para o S.U.R.A.: Ajustes do celular › S.U.R.A. › Microfone.",
        "Abrir ajustes do celular",
        "Agora não",
      ]),
    );

    const openButton = tree.root
      .findAll((node) => typeof node.props.onPress === "function" && node.props.label === "Abrir ajustes do celular")
      .at(0);
    await act(async () => {
      openButton.props.onPress();
      await settle();
    });
    expect(openSettings).toHaveBeenCalled();
    expect(onClose).toHaveBeenCalled();

    controller.dismissDenied();
    expect(controller.getState().status).toBe(VOICE_RECORDER_STATUS.IDLE);
    openSettings.mockRestore();
  });
});
