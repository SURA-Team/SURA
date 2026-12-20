import { useAudioPlayer, useAudioPlayerStatus } from "expo-audio";
import { useEffect, useMemo, useRef } from "react";
import { PanResponder, Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { Waveform } from "@/features/chat/components/AttachmentBubble/AudioPlayback";
import {
  RECORDING_CANCEL_HINT,
  RECORDING_LIMIT_LABEL,
  RECORDING_LIMIT_NOTICE,
  formatDuration,
} from "@/features/chat/attachment-model";
import { VOICE_RECORDER_STATUS } from "@/features/chat/voice-recorder-model";
import { colors, fontVariants } from "@/theme";

const BUTTON_SIZE = 44;
// Distância do arraste para a esquerda que cancela (CHAT 29.09).
const CANCEL_SWIPE_DISTANCE = 80;

/** Ação do leitor de tela que faz o mesmo que deslizar (CHAT 29.09). */
export const CANCEL_RECORDING_ACTION = Object.freeze({ name: "cancelRecording", label: "Cancelar gravação" });

/** Gravando (CHAT 29.09): ponto vermelho, tempo, limite, forma de onda e parar. */
function RecordingBar({ elapsedMs, onStop, onCancel }) {
  const responder = useMemo(
    () =>
      PanResponder.create({
        onMoveShouldSetPanResponder: (_, gesture) => Math.abs(gesture.dx) > 12 && Math.abs(gesture.dy) < 24,
        onPanResponderRelease: (_, gesture) => {
          if (gesture.dx <= -CANCEL_SWIPE_DISTANCE) onCancel();
        },
      }),
    [onCancel],
  );
  const seconds = Math.floor(elapsedMs / 1000);

  return (
    <View
      accessibilityActions={[CANCEL_RECORDING_ACTION]}
      onAccessibilityAction={(event) => {
        if (event?.nativeEvent?.actionName === CANCEL_RECORDING_ACTION.name) onCancel();
      }}
      style={styles.recording}
      testID="voice-recorder-recording"
      {...responder.panHandlers}
    >
      <View style={styles.row}>
        <View style={styles.dot} />
        <Text accessibilityLabel={`Gravando, ${formatDuration(seconds)}`} style={styles.elapsed}>
          {formatDuration(seconds)}
        </Text>
        <Text style={styles.limit}>{RECORDING_LIMIT_LABEL}</Text>
        <View style={styles.waveform}>
          <Waveform color={colors.palette.primary[600]} playedColor={colors.palette.primary[600]} progress={0} />
        </View>
        <Pressable
          accessibilityLabel="Parar gravação"
          accessibilityRole="button"
          onPress={onStop}
          style={({ pressed }) => [styles.round, styles.stop, pressed && styles.pressed]}
          testID="voice-recorder-stop"
        >
          <Icon color={colors.text.onBrand} name="stop-square" size={20} />
        </Pressable>
      </View>
      <Pressable accessibilityRole="button" hitSlop={8} onPress={onCancel} testID="voice-recorder-cancel">
        <Text style={styles.cancelHint}>{RECORDING_CANCEL_HINT}</Text>
      </Pressable>
    </View>
  );
}

/** Gravação pronta (CHAT 29.10 e 29.11): descartar, ouvir e enviar. */
function RecordedBar({ recording, limitReached, onDiscard, onSend }) {
  const player = useAudioPlayer(recording.uri);
  const status = useAudioPlayerStatus(player);
  const playing = Boolean(status?.playing);
  const total = status?.duration > 0 ? status.duration : recording.durationSeconds;
  const progress = total > 0 ? (status?.currentTime ?? 0) / total : 0;
  const sentRef = useRef(false);

  useEffect(() => {
    if (status?.didJustFinish) {
      player.pause();
      player.seekTo(0);
    }
  }, [status?.didJustFinish, player]);

  return (
    <View style={styles.recorded} testID="voice-recorder-recorded">
      {limitReached ? (
        <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.notice} testID="voice-recorder-limit">
          <Icon color={colors.text.onBrand} name="info" size={18} />
          <Text style={styles.noticeText}>{RECORDING_LIMIT_NOTICE}</Text>
        </View>
      ) : null}
      <View style={styles.row}>
        <Pressable
          accessibilityLabel="Descartar áudio"
          accessibilityRole="button"
          onPress={() => {
            player.pause();
            onDiscard();
          }}
          style={({ pressed }) => [styles.round, styles.discard, pressed && styles.pressed]}
          testID="voice-recorder-discard"
        >
          <Icon color={colors.palette.red[500]} name="trash-phosphor" size={20} />
        </Pressable>
        <View style={styles.pill}>
          <Pressable
            accessibilityLabel={playing ? "Pausar áudio" : "Ouvir áudio"}
            accessibilityRole="button"
            onPress={() => (playing ? player.pause() : player.play())}
            style={styles.play}
          >
            <Icon color={colors.text.onBrand} name={playing ? "pause" : "play"} size={16} />
          </Pressable>
          <View style={styles.waveform}>
            <Waveform progress={progress} />
          </View>
          <Text style={styles.pillDuration}>{formatDuration(recording.durationSeconds)}</Text>
        </View>
        <Pressable
          accessibilityLabel="Enviar áudio"
          accessibilityRole="button"
          onPress={() => {
            if (sentRef.current) return;
            sentRef.current = true;
            player.pause();
            onSend();
          }}
          style={({ pressed }) => [styles.round, styles.send, pressed && styles.pressed]}
          testID="voice-recorder-send"
        >
          <Icon color={colors.text.onBrand} name="send" size={20} />
        </Pressable>
      </View>
    </View>
  );
}

/**
 * Barra da gravação no lugar do campo de escrever (SPEC-029, T046; CHAT 29.09
 * a 29.11). `recorder` é o `useVoiceRecorder`; `onSend(recording)` envia o
 * áudio pronto.
 */
export default function VoiceRecorder({ recorder, onSend }) {
  if (recorder.status === VOICE_RECORDER_STATUS.RECORDING) {
    return <RecordingBar elapsedMs={recorder.elapsedMs} onCancel={recorder.cancel} onStop={recorder.stop} />;
  }
  if (recorder.status === VOICE_RECORDER_STATUS.RECORDED && recorder.recording) {
    return (
      <RecordedBar
        limitReached={recorder.limitReached}
        onDiscard={recorder.discard}
        onSend={() => {
          const recording = recorder.take();
          if (recording) onSend(recording);
        }}
        recording={recorder.recording}
      />
    );
  }

  return null;
}

/** Se a barra da gravação toma o lugar do campo de escrever. */
export function isRecorderActive(recorder) {
  return (
    recorder?.status === VOICE_RECORDER_STATUS.RECORDING ||
    (recorder?.status === VOICE_RECORDER_STATUS.RECORDED && Boolean(recorder.recording))
  );
}

const styles = StyleSheet.create({
  recording: { padding: 12, gap: 8 },
  recorded: { padding: 12, gap: 8 },
  row: { flexDirection: "row", alignItems: "center", gap: 8 },
  dot: { width: 12, height: 12, borderRadius: 6, backgroundColor: colors.palette.red[500] },
  elapsed: {
    fontSize: 16,
    lineHeight: 22,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  limit: {
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  waveform: { flex: 1, overflow: "hidden" },
  round: {
    width: BUTTON_SIZE,
    height: BUTTON_SIZE,
    borderRadius: BUTTON_SIZE / 2,
    alignItems: "center",
    justifyContent: "center",
  },
  stop: { backgroundColor: colors.palette.red[500] },
  discard: { backgroundColor: colors.palette.red[50] },
  send: { backgroundColor: colors.palette.primary[600] },
  pressed: { opacity: 0.72 },
  cancelHint: {
    textAlign: "center",
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[500],
  },
  pill: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingLeft: 6,
    paddingRight: 10,
    paddingVertical: 6,
    borderRadius: 22,
    backgroundColor: colors.palette.primary[50],
  },
  play: {
    width: 32,
    height: 32,
    borderRadius: 16,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[600],
  },
  pillDuration: {
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
  notice: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderRadius: 12,
    backgroundColor: colors.palette.grey[900],
  },
  noticeText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.medium,
    color: colors.text.onBrand,
  },
});
