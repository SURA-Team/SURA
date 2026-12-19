import {
  RecordingPresets,
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioRecorder,
} from "expo-audio";
import { useEffect, useMemo, useSyncExternalStore } from "react";
import { createVoiceRecorderController } from "./voice-recorder-model";

// Gravador de áudio do Chat (SPEC-029, T045): `expo-audio` (A8; pesquisa, R8),
// no formato do ADR-053 (AAC em MPEG-4, `.m4a`, o `HIGH_QUALITY`). A lógica do
// limite, do cancelar e da permissão fica em `voice-recorder-model.js`.

/**
 * `{ status, elapsedMs, recording, limitReached, start, stop, cancel, discard,
 * take, dismissDenied }`. Ao sair da tela, a gravação em andamento é cancelada.
 */
export default function useVoiceRecorder() {
  // O gravador do `expo-audio` é o mesmo objeto enquanto as opções não mudam.
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);

  const controller = useMemo(
    () =>
      createVoiceRecorderController({
        requestPermission: () => requestRecordingPermissionsAsync(),
        setRecordingMode: (recording) =>
          setAudioModeAsync({ allowsRecording: recording, playsInSilentMode: true }),
        recorder: {
          prepare: () => recorder.prepareToRecordAsync(),
          record: () => recorder.record(),
          stop: () => recorder.stop(),
          uri: () => recorder.uri ?? null,
        },
      }),
    [recorder],
  );

  useEffect(
    () => () => {
      controller.cancel();
      controller.dispose();
    },
    [controller],
  );

  const state = useSyncExternalStore(controller.subscribe, controller.getState, controller.getState);

  return {
    ...state,
    start: controller.start,
    stop: controller.stop,
    cancel: controller.cancel,
    discard: controller.discard,
    take: controller.take,
    dismissDenied: controller.dismissDenied,
  };
}
