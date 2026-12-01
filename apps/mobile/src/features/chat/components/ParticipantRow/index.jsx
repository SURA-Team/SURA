import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Chip from "@/components/ui/Chip";
import { describeParticipant } from "@/features/chat/group-model";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Participante no detalhe do grupo ou canal (CHAT 22.11 a 22.13): foto ou
 * iniciais (Avatar do Design System), nome, cargo e propriedade, a etiqueta
 * "Dono" e, para quem gerencia, as ações. Nunca telefone nem e-mail
 * (DEC-003 q3).
 *
 * @param {string} [publication] no canal manual, "Publica" ou "Só lê".
 * @param {() => void} [onTogglePublication] liberar ou retirar a publicação,
 *   presente só para quem gerencia o canal manual (`canTogglePublication`).
 * @param {() => void} [onRemove] presente só quando a pessoa pode ser removida
 *   (`canRemoveParticipant`).
 */
export default function ParticipantRow({
  participant,
  viewerId,
  publication,
  onTogglePublication,
  onRemove,
  disabled = false,
}) {
  const { name, detail, avatar, isOwner } = describeParticipant(participant, viewerId);
  const toggleLabel = participant?.canPublish ? "Retirar publicação" : "Liberar publicação";

  return (
    <View
      accessibilityLabel={[name, isOwner ? "dono" : null, publication?.toLowerCase(), detail]
        .filter(Boolean)
        .join(", ")}
      style={styles.row}
    >
      <Avatar name={avatar.name} size={40} uri={avatar.uri} />
      <View style={styles.texts}>
        <Text numberOfLines={1} style={styles.name}>
          {name}
        </Text>
        {detail ? (
          <Text numberOfLines={1} style={styles.detail}>
            {detail}
          </Text>
        ) : null}
        {publication ? <Text style={styles.publication}>{publication}</Text> : null}
      </View>
      {isOwner ? <Chip label="Dono" /> : null}
      {onTogglePublication || onRemove ? (
        <View style={styles.actions}>
          {onTogglePublication ? (
            <Pressable
              accessibilityLabel={`${toggleLabel} de ${name}`}
              accessibilityRole="button"
              accessibilityState={{ disabled }}
              disabled={disabled}
              hitSlop={8}
              onPress={onTogglePublication}
            >
              <Text style={[styles.toggle, disabled && styles.disabled]}>{toggleLabel}</Text>
            </Pressable>
          ) : null}
          {onRemove ? (
            <Pressable
              accessibilityLabel={`Remover ${name}`}
              accessibilityRole="button"
              accessibilityState={{ disabled }}
              disabled={disabled}
              hitSlop={8}
              onPress={onRemove}
            >
              <Text style={[styles.remove, disabled && styles.disabled]}>Remover</Text>
            </Pressable>
          ) : null}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    minHeight: 64,
    paddingVertical: 10,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderBottomWidth: 1,
    borderBottomColor: colors.border.subtle,
  },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.primary,
  },
  detail: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  publication: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.brand.primary,
  },
  actions: { alignItems: "flex-end", gap: 8 },
  toggle: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.brand.primary,
  },
  remove: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.palette.red[900],
  },
  disabled: { opacity: 0.5 },
});
