import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import {
  colleagueAccessibilityLabel,
  describeColleague,
} from "@/features/chat/conversation-presentation";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Colega no resultado da busca da nova conversa (CHAT 22.04): foto ou
 * iniciais (Avatar do Design System), nome e, abaixo, o cargo e a
 * propriedade. Nunca telefone nem e-mail (DEC-003 q3).
 *
 * `disabled` bloqueia o toque enquanto outra conversa abre ou sem conexão;
 * `busy` marca a linha do colega cuja conversa está abrindo.
 */
export default function ColleagueRow({ profile, onPress, disabled = false, busy = false }) {
  const { name, detail, avatar } = describeColleague(profile);

  return (
    <Pressable
      accessibilityHint="Abre a conversa com este colega"
      accessibilityLabel={colleagueAccessibilityLabel(profile)}
      accessibilityRole="button"
      accessibilityState={{ disabled, busy }}
      disabled={disabled}
      onPress={() => onPress?.(profile)}
      style={({ pressed }) => [styles.row, pressed && styles.pressed, disabled && !busy && styles.disabled]}
    >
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
      <Icon color={colors.icon.muted} name="chevron-right" size={18} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    minHeight: 72,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderBottomWidth: 1,
    borderBottomColor: colors.border.subtle,
  },
  pressed: { opacity: 0.72 },
  disabled: { opacity: 0.5 },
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
});
