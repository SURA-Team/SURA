import { StyleSheet, Text, View } from "react-native";
import { PRESENCE_STATUS } from "@/services/chat/chat-types";
import { colors, fontVariants } from "@/theme";

// Presença do colega (SPEC-027; CHAT 27.01 a 27.04): "Online" ou "Ausente".
// Sem estado (`null`), não há indicador: perfil restrito, inativado, colega
// ainda sem resposta e sem conexão (CHAT 27.03, 27.06 e 27.07).

export const PRESENCE_LABEL = Object.freeze({
  [PRESENCE_STATUS.ONLINE]: "Online",
  [PRESENCE_STATUS.AWAY]: "Ausente",
});

/** Cor do ponto: verde para online, cinza para ausente. */
export function presenceDotColorOf(presence, { onAvatar = false } = {}) {
  if (presence === PRESENCE_STATUS.ONLINE) {
    return onAvatar ? colors.palette.green[500] : colors.palette.green[600];
  }

  return colors.palette.grey[400];
}

/** Cor do texto: verde para online, a cor apagada para ausente. */
export function presenceTextColorOf(presence) {
  return presence === PRESENCE_STATUS.ONLINE ? colors.palette.green[700] : colors.text.muted;
}

/** Ponto e texto à direita da linha da pessoa (busca e detalhe do grupo). */
export default function PresenceIndicator({ presence }) {
  const label = PRESENCE_LABEL[presence];
  if (!label) return null;

  return (
    <View style={styles.row} testID={`presenca-${presence}`}>
      <View style={[styles.dot, { backgroundColor: presenceDotColorOf(presence) }]} />
      <Text numberOfLines={1} style={[styles.label, { color: presenceTextColorOf(presence) }]}>
        {label}
      </Text>
    </View>
  );
}

/**
 * Ponto no canto do avatar, no cabeçalho da conversa 1 pra 1 (CHAT 27.01 e 27.02), na
 * lista de conversas (CHAT 22.01), na busca de colegas (CHAT 27.03) e nos participantes
 * do grupo (CHAT 27.04).
 */
export function AvatarPresenceDot({ presence, size }) {
  if (!PRESENCE_LABEL[presence]) return null;

  // 12, com a borda, nos avatares de 40 e de 48 dos frames.
  const diameter = Math.min(12, Math.round(size * 0.3));

  return (
    <View
      importantForAccessibility="no-hide-descendants"
      style={[
        styles.avatarDot,
        {
          width: diameter,
          height: diameter,
          borderRadius: diameter / 2,
          backgroundColor: presenceDotColorOf(presence, { onAvatar: true }),
        },
      ]}
      testID={`presenca-avatar-${presence}`}
    />
  );
}

const styles = StyleSheet.create({
  row: { flexShrink: 0, flexDirection: "row", alignItems: "center", gap: 6 },
  dot: { width: 8, height: 8, borderRadius: 4 },
  // 13 por 19 nos frames (CHAT 27.03 e 27.04); não está nas escalas do tema.
  label: { ...fontVariants.inter.medium, fontSize: 13, lineHeight: 19 },
  avatarDot: {
    position: "absolute",
    right: 0,
    bottom: 0,
    borderWidth: 2,
    borderColor: colors.surface.default,
  },
});
