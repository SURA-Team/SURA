import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import {
  colleagueAccessibilityLabel,
  describeColleague,
} from "@/features/chat/conversation-presentation";
import { colors, fontVariants, typography } from "@/theme";

/** Papel da linha quando ela seleciona: vários colegas ou um só. */
export const COLLEAGUE_SELECTION = Object.freeze({
  MULTIPLE: "checkbox",
  SINGLE: "radio",
});

/**
 * Colega no resultado da busca (CHAT 22.04, 22.07 e 22.23) ou na escolha do
 * novo dono (CHAT 22.17): foto ou iniciais (Avatar do Design System), nome e,
 * abaixo, o cargo e a propriedade. Nunca telefone nem e-mail (DEC-003 q3).
 *
 * Sem `selected`, a linha abre a conversa com o colega (nova conversa). Com
 * `selected`, ela marca e desmarca o colega: `selection` diz se a escolha é de
 * vários (`MULTIPLE`, participantes) ou de um só (`SINGLE`, novo dono).
 *
 * `disabled` bloqueia o toque enquanto outra ação corre ou sem conexão;
 * `busy` marca a linha do colega cuja conversa está abrindo.
 */
export default function ColleagueRow({
  profile,
  onPress,
  disabled = false,
  busy = false,
  selected,
  selection = COLLEAGUE_SELECTION.MULTIPLE,
  accessibilityHint,
}) {
  const { name, detail, avatar } = describeColleague(profile);
  const isSelectable = typeof selected === "boolean";
  const hint =
    accessibilityHint ??
    (isSelectable
      ? selected
        ? "Retira este colega da seleção"
        : "Escolhe este colega"
      : "Abre a conversa com este colega");

  return (
    <Pressable
      accessibilityHint={hint}
      accessibilityLabel={colleagueAccessibilityLabel(profile)}
      accessibilityRole={isSelectable ? selection : "button"}
      accessibilityState={
        isSelectable ? { disabled, checked: selected } : { disabled, busy }
      }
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
      {isSelectable ? (
        <Icon
          color={selected ? colors.brand.primary : colors.icon.muted}
          name={selected ? "check-circle-fill" : "check-circle"}
          size={22}
        />
      ) : (
        <Icon color={colors.icon.muted} name="chevron-right" size={18} />
      )}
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
