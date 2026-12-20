// Substituto do `expo-audio` nos testes (SPEC-029). O módulo nativo não existe
// no Jest, e o pacote falha ao carregar sem ele. Os testes da gravação usam
// `voice-recorder-model.js`, sem o `expo-audio`; aqui ficam só os pontos que a
// tela chama, sem gravar nem tocar nada.
const recorder = {
  uri: null,
  prepareToRecordAsync: jest.fn(async () => undefined),
  record: jest.fn(),
  stop: jest.fn(async () => undefined),
};

const player = {
  play: jest.fn(),
  pause: jest.fn(),
  seekTo: jest.fn(async () => undefined),
  remove: jest.fn(),
};

module.exports = {
  RecordingPresets: { HIGH_QUALITY: {}, LOW_QUALITY: {} },
  useAudioRecorder: jest.fn(() => recorder),
  useAudioRecorderState: jest.fn(() => ({ canRecord: false, isRecording: false, durationMillis: 0 })),
  requestRecordingPermissionsAsync: jest.fn(async () => ({ granted: true, status: "granted", canAskAgain: true })),
  getRecordingPermissionsAsync: jest.fn(async () => ({ granted: true, status: "granted", canAskAgain: true })),
  setAudioModeAsync: jest.fn(async () => undefined),
  useAudioPlayer: jest.fn(() => player),
  useAudioPlayerStatus: jest.fn(() => ({
    currentTime: 0,
    duration: 0,
    playing: false,
    didJustFinish: false,
    isLoaded: false,
  })),
  createAudioPlayer: jest.fn(() => player),
};
