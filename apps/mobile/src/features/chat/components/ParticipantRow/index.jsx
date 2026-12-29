import { Pressable, StyleSheet, Text, useWindowDimensions, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import { RoleTag, ROLE_TAG_TONES, rowDivider } from "@/features/chat/components/ChatParts";
import PresenceIndicator, {
  AvatarPresenceDot,
  PRESENCE_LABEL,
} from "@/features/chat/components/PresenceIndicator";
import { describeParticipant } from "@/features/chat/group-model";
import { colors, fontVariants, typography } from "@/theme";

// Espaço que o nome pede na linha dele, com a letra normal. Sem esse espaço, como na
// letra grande do sistema, "Dono" desce inteiro para a linha de baixo.
const NAME_WIDTH = 100;

/**
 * Participante no detalhe do grupo ou canal (CHAT 22.11 a 22.13 e 27.04): foto ou
 * iniciais coloridas, nome ("Você" para a própria pessoa) com a etiqueta "Dono", no
 * grupo e no canal manual (DEC-026 q4), cargo e propriedade. À direita, a presença, no
 * canal manual "Publica" ou "Só lê", e o "Remover" de quem gerencia. Nunca telefone
 * nem e-mail (DEC-003 q3).
 *
 * @param {string} [publication] no canal manual, "Publica" ou "Só lê".
 * @param {() => void} [onTogglePublication] liberar ou retirar a publicação,
 *   presente só para quem gerencia o canal manual (`canTogglePublication`):
 *   tocar no participante abre a confirmação (CHAT 22.13 e 22.24).
 * @param {() => void} [onRemove] presente só quando a pessoa pode ser removida
 *   (`canRemoveParticipant`).
 * @param {boolean} [isLast] tira a divisória da última linha do cartão.
 * @param {"online" | "away" | null} [presence] presença no detalhe do grupo, na
 *   foto e à direita (SPEC-027, CHAT 27.04); `null` não mostra indicador, como no
 *   canal.
 */
export default function ParticipantRow({
  participant,
  viewerId,
  publication,
  onTogglePublication,
  onRemove,
  disabled = false,
  isLast = false,
  presence = null,
}) {
  const { fontScale } = useWindowDimensions();
  const { name, detail, avatar, isOwner } = describeParticipant(participant, viewerId);
  const toggleLabel = participant?.canPublish ? "Retirar a publicação" : "Liberar a publicação";
  const presenceLabel = PRESENCE_LABEL[presence];
  const label = [name, isOwner ? "dono" : null, publication?.toLowerCase(), detail, presenceLabel]
    .filter(Boolean)
    .join(", ");

  const content = (
    <>
      <View>
        <Avatar colored name={avatar.name} size={48} uri={avatar.uri} />
        <AvatarPresenceDot presence={presence} size={48} />
      </View>
      <View style={styles.texts}>
        <View style={styles.nameLine}>
          <Text numberOfLines={1} style={[styles.name, { flexBasis: NAME_WIDTH * fontScale }]}>
            {name}
          </Text>
          {isOwner ? <RoleTag label="Dono" tone={ROLE_TAG_TONES.OWNER} /> : null}
        </View>
        {detail ? (
          <Text numberOfLines={1} style={styles.detail}>
            {detail}
          </Text>
        ) : null}
      </View>
      {presenceLabel || publication || onRemove ? (
        <View style={styles.tags}>
          <PresenceIndicator presence={presence} />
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
      ) : null}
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
  nameLine: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", columnGap: 6, rowGap: 2 },
  name: {
    flexGrow: 1,
    flexShrink: 1,
    minWidth: 0,
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  detail: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  tags: { alignItems: "flex-end", gap: 6 },
  remove: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.palette.red[700],
  },
  disabled: { opacity: 0.5 },
});
