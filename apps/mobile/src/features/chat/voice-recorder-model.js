import { CHAT_AUDIO_MAX_SECONDS } from "@/services/chat/chat-types";
import { AUDIO_CONTENT_TYPE } from "./attachment-model";

// Gravação de áudio do Chat (SPEC-029, T045; cenários 3.3 a 3.5), fora do
// React e do `expo-audio`, para os testes: pede o microfone na hora de usar,
// para sozinha nos 5 minutos (CHAT 29.11) e deixa enviar ou descartar (CHAT
// 29.10). Cancelar não envia nada. `useVoiceRecorder` liga ao gravador.

export const VOICE_RECORDER_STATUS = Object.freeze({
  IDLE: "idle",
  // Pedindo o microfone ou preparando o gravador.
  STARTING: "starting",
  RECORDING: "recording",
  // Gravação pronta para enviar ou descartar (CHAT 29.10 e 29.11).
  RECORDED: "recorded",
  // Microfone negado: o aviso com o caminho para conceder (CHAT 29.13).
  DENIED: "denied",
});

const TICK_MS = 250;
const LIMIT_MS = CHAT_AUDIO_MAX_SECONDS * 1000;

/** Nome do arquivo gravado, só para o registro no Serviço de Arquivos. */
function recordingNameOf(date) {
  const pad = (value) => String(value).padStart(2, "0");
  return `audio-${date.getFullYear()}${pad(date.getMonth() + 1)}${pad(date.getDate())}-${pad(date.getHours())}${pad(
    date.getMinutes(),
  )}${pad(date.getSeconds())}.m4a`;
}

/**
 * @param {{
 *   requestPermission: () => Promise<{ granted: boolean }>,
 *   recorder: { prepare: () => Promise<void>, record: () => void, stop: () => Promise<void>,
 *     uri: () => string | null },
 *   setRecordingMode?: (recording: boolean) => Promise<void>,
 *   now?: () => number,
 *   setInterval?: typeof setInterval, clearInterval?: typeof clearInterval,
 *   setTimeout?: typeof setTimeout, clearTimeout?: typeof clearTimeout,
 * }} deps
 */
export function createVoiceRecorderController(deps) {
  const now = deps.now ?? (() => Date.now());
  const timers = {
    setInterval: deps.setInterval ?? setInterval,
    clearInterval: deps.clearInterval ?? clearInterval,
    setTimeout: deps.setTimeout ?? setTimeout,
    clearTimeout: deps.clearTimeout ?? clearTimeout,
  };
  const setRecordingMode = deps.setRecordingMode ?? (async () => {});
  const listeners = new Set();
  let state = { status: VOICE_RECORDER_STATUS.IDLE, elapsedMs: 0, recording: null, limitReached: false };
  let startedAt = 0;
  let ticker = null;
  let limitTimer = null;
  // Invalida o que estava em andamento quando a pessoa cancela.
  let session = 0;

  function setState(changes) {
    state = { ...state, ...changes };
    for (const listener of [...listeners]) listener(state);
  }

  function clearTimers() {
    if (ticker) timers.clearInterval(ticker);
    if (limitTimer) timers.clearTimeout(limitTimer);
    ticker = null;
    limitTimer = null;
  }

  /** Começa a gravar. Pede o microfone na hora (pesquisa, R8). */
  async function start() {
    if (state.status !== VOICE_RECORDER_STATUS.IDLE) return false;
    const current = ++session;
    setState({ status: VOICE_RECORDER_STATUS.STARTING, elapsedMs: 0, recording: null, limitReached: false });

    let granted = false;
    try {
      granted = Boolean((await deps.requestPermission())?.granted);
    } catch {
      granted = false;
    }
    if (current !== session) return false;
    if (!granted) {
      setState({ status: VOICE_RECORDER_STATUS.DENIED });
      return false;
    }

    try {
      await setRecordingMode(true);
      await deps.recorder.prepare();
      if (current !== session) return false;
      deps.recorder.record();
    } catch {
      if (current === session) setState({ status: VOICE_RECORDER_STATUS.IDLE });
      return false;
    }

    startedAt = now();
    setState({ status: VOICE_RECORDER_STATUS.RECORDING, elapsedMs: 0 });
    ticker = timers.setInterval(() => {
      setState({ elapsedMs: Math.min(LIMIT_MS, now() - startedAt) });
    }, TICK_MS);
    // Para sozinha no limite (CHAT 29.11).
    limitTimer = timers.setTimeout(() => {
      finish({ limitReached: true });
    }, LIMIT_MS);

    return true;
  }

  /** Para a gravação e deixa enviar ou descartar (CHAT 29.10). */
  async function finish({ limitReached = false } = {}) {
    if (state.status !== VOICE_RECORDER_STATUS.RECORDING) return;
    const current = session;
    clearTimers();
    const elapsedMs = limitReached ? LIMIT_MS : Math.min(LIMIT_MS, now() - startedAt);
    try {
      await deps.recorder.stop();
    } catch {
      // A gravação até aqui ainda vale, se o arquivo existir.
    }
    await setRecordingMode(false).catch(() => {});
    if (current !== session) return;

    const uri = deps.recorder.uri();
    if (!uri) {
      setState({ status: VOICE_RECORDER_STATUS.IDLE, elapsedMs: 0 });
      return;
    }
    const durationSeconds = Math.min(CHAT_AUDIO_MAX_SECONDS, Math.max(1, Math.round(elapsedMs / 1000)));
    setState({
      status: VOICE_RECORDER_STATUS.RECORDED,
      elapsedMs,
      limitReached,
      recording: {
        uri,
        name: recordingNameOf(new Date(now())),
        contentType: AUDIO_CONTENT_TYPE,
        durationSeconds,
      },
    });
  }

  /** Cancela a gravação em andamento: nada é enviado (cenário 3.4). */
  async function cancel() {
    const wasRecording = state.status === VOICE_RECORDER_STATUS.RECORDING;
    session += 1;
    clearTimers();
    setState({ status: VOICE_RECORDER_STATUS.IDLE, elapsedMs: 0, recording: null, limitReached: false });
    if (wasRecording) {
      try {
        await deps.recorder.stop();
      } catch {
        // Nada a fazer: a gravação já foi descartada.
      }
      await setRecordingMode(false).catch(() => {});
    }
  }

  /** Descarta a gravação pronta (CHAT 29.10, lixeira). */
  function discard() {
    if (state.status !== VOICE_RECORDER_STATUS.RECORDED) return;
    setState({ status: VOICE_RECORDER_STATUS.IDLE, elapsedMs: 0, recording: null, limitReached: false });
  }

  /** Entrega a gravação pronta para o envio e volta ao começo. */
  function take() {
    if (state.status !== VOICE_RECORDER_STATUS.RECORDED || !state.recording) return null;
    const { recording } = state;
    setState({ status: VOICE_RECORDER_STATUS.IDLE, elapsedMs: 0, recording: null, limitReached: false });
    return recording;
  }

  /** Fecha o aviso do microfone negado (CHAT 29.13, "Agora não"). */
  function dismissDenied() {
    if (state.status === VOICE_RECORDER_STATUS.DENIED) setState({ status: VOICE_RECORDER_STATUS.IDLE });
  }

  function dispose() {
    session += 1;
    clearTimers();
    listeners.clear();
  }

  return {
    start,
    stop: () => finish(),
    cancel,
    discard,
    take,
    dismissDenied,
    dispose,
    getState: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}
