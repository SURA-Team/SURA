import { useAudioPlayer, useAudioPlayerStatus } from "expo-audio";
import { useEffect } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { formatDuration } from "@/features/chat/attachment-model";
import { colors, fontVariants } from "@/theme";

// Alturas das barras da forma de onda (CHAT 29.06, 29.09 a 29.11). A forma é
// só ilustrativa: o contrato não traz a amplitude do áudio.
export const WAVEFORM_BARS = Object.freeze([
  8, 14, 20, 12, 24, 16, 10, 22, 18, 12, 8, 16, 20, 14, 10, 18, 24, 12, 8, 14, 20, 16, 10, 12,
]);

/**
 * Forma de onda: as barras já tocadas na cor forte e as outras na clara.
 *
 * @param {{ progress: number, isOwn?: boolean, color?: string, playedColor?: string,
 *   bars?: number }} props
 */
export function Waveform({ progress = 0, isOwn = false, color, playedColor, bars = WAVEFORM_BARS.length }) {
  const played = Math.round(Math.min(1, Math.max(0, progress)) * bars);
  const strong = playedColor ?? (isOwn ? colors.text.onBrand : colors.palette.primary[600]);
  const light = color ?? (isOwn ? colors.palette.primary[300] : colors.palette.primary[200]);

  return (
    <View accessibilityElementsHidden importantForAccessibility="no-hide-descendants" style={styles.waveform}>
      {WAVEFORM_BARS.slice(0, bars).map((height, index) => (
        <View
          key={index}
          style={[styles.bar, { height, backgroundColor: index < played ? strong : light }]}
        />
      ))}
    </View>
  );
}

/**
 * Reprodução do áudio do balão (SPEC-029, T046; CHAT 29.06): tocar e pausar,
 * a forma de onda andando e a duração. O ícone de pausa não está no frame
 * (pedido à UX/UI).
 *
 * @param {{ url: string, durationSeconds?: number, isOwn?: boolean }} props
 */
export default function AudioPlayback({ url, durationSeconds, isOwn = false }) {
  const player = useAudioPlayer(url);
  const status = useAudioPlayerStatus(player);
  const total = status?.duration > 0 ? status.duration : durationSeconds || 0;
  const progress = total > 0 ? (status?.currentTime ?? 0) / total : 0;
  const playing = Boolean(status?.playing);

  useEffect(() => {
    // Ao terminar, volta ao começo para tocar de novo.
    if (status?.didJustFinish) {
      player.pause();
      player.seekTo(0);
    }
  }, [status?.didJustFinish, player]);

  function toggle() {
    if (playing) player.pause();
    else player.play();
  }

  return (
    <View style={styles.row} testID="attachment-audio">
      <Pressable
        accessibilityLabel={playing ? "Pausar áudio" : "Tocar áudio"}
        accessibilityRole="button"
        hitSlop={4}
        onPress={toggle}
        style={[styles.play, isOwn && styles.playOwn]}
      >
        <Icon
          color={isOwn ? colors.palette.primary[600] : colors.text.onBrand}
          name={playing ? "pause" : "play"}
          size={16}
        />
      </Pressable>
      <Waveform isOwn={isOwn} progress={playing || progress < 1 ? progress : 0} />
      <Text style={[styles.duration, isOwn && styles.durationOwn]}>{formatDuration(durationSeconds)}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: 10, minWidth: 220 },
  play: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[600],
  },
  playOwn: { backgroundColor: colors.text.onBrand },
  waveform: { flexDirection: "row", alignItems: "center", gap: 2, height: 24 },
  bar: { width: 3, borderRadius: 2 },
  duration: {
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[500],
  },
  durationOwn: { color: colors.palette.primary[100] },
});
