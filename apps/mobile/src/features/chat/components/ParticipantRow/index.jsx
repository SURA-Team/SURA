import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import { RoleTag, ROLE_TAG_TONES, rowDivider } from "@/features/chat/components/ChatParts";
import { describeParticipant } from "@/features/chat/group-model";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Participante no detalhe do grupo ou canal (CHAT 22.11 a 22.13): foto ou
 * iniciais (Avatar do Design System), nome ("Você" para a própria pessoa),
 * cargo e propriedade, e, à direita, a etiqueta "Dono" no grupo ou
 * "Gerencia" no canal manual, no canal manual "Publica" ou "Só lê", e o
 * "Remover" de quem gerencia. Nunca telefone nem e-mail (DEC-003 q3).
 *
 * @param {boolean} [isManualChannel] no canal manual, o dono aparece como quem
 *   gerencia o canal (CHAT 22.13).
 * @param {string} [publication] no canal manual, "Publica" ou "Só lê".
 * @param {() => void} [onTogglePublication] liberar ou retirar a publicação,
 *   presente só para quem gerencia o canal manual (`canTogglePublication`):
 *   tocar no participante abre a confirmação (CHAT 22.13 e 22.24).
 * @param {() => void} [onRemove] presente só quando a pessoa pode ser removida
 *   (`canRemoveParticipant`).
 * @param {boolean} [isLast] tira a divisória da última linha do cartão.
 */
export default function ParticipantRow({
  participant,
  viewerId,
  isManualChannel = false,
  publication,
  onTogglePublication,
  onRemove,
  disabled = false,
  isLast = false,
}) {
  const { name, detail, avatar, isOwner } = describeParticipant(participant, viewerId);
  const toggleLabel = participant?.canPublish ? "Retirar a publicação" : "Liberar a publicação";
  const ownerTag = isManualChannel
    ? { label: "Gerencia", tone: ROLE_TAG_TONES.MANAGES, spoken: "gerencia o canal" }
    : { label: "Dono", tone: ROLE_TAG_TONES.OWNER, spoken: "dono" };
  const label = [name, isOwner ? ownerTag.spoken : null, publication?.toLowerCase(), detail]
    .filter(Boolean)
    .join(", ");

  const content = (
    <>
      <Avatar name={avatar.name} size={44} uri={avatar.uri} />
      <View style={styles.texts}>
        <Text numberOfLines={1} style={styles.name}>
          {name}
        </Text>
        {detail ? (
          <Text numberOfLines={1} style={styles.detail}>
            {detail}
          </Text>
        ) : null}
      </View>
      <View style={styles.tags}>
        {isOwner ? <RoleTag label={ownerTag.label} tone={ownerTag.tone} /> : null}
        {publication ? (
          <RoleTag
            label={publication}
            tone={participant?.canPublish ? ROLE_TAG_TONES.PUBLISHES : ROLE_TAG_TONES.READS}
          />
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
    </>
  );

  if (onTogglePublication) {
    return (
      <Pressable
        accessibilityHint={`${toggleLabel} de ${name}`}
        accessibilityLabel={label}
        accessibilityRole="button"
        accessibilityState={{ disabled }}
        disabled={disabled}
        onPress={onTogglePublication}
        style={({ pressed }) => [styles.row, !isLast && rowDivider, pressed && styles.pressed]}
      >
        {content}
      </Pressable>
    );
  }

  return (
    <View accessibilityLabel={label} style={[styles.row, !isLast && rowDivider]}>
      {content}
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    minHeight: 72,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  pressed: { opacity: 0.72 },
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
  tags: { alignItems: "flex-end", gap: 6 },
  remove: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.palette.red[700],
  },
  disabled: { opacity: 0.5 },
});
