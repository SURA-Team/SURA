import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import { rowDivider, SelectionMark } from "@/features/chat/components/ChatParts";
import PresenceIndicator, {
  AvatarPresenceDot,
  PRESENCE_LABEL,
} from "@/features/chat/components/PresenceIndicator";
import {
  colleagueAccessibilityLabel,
  describeColleague,
} from "@/features/chat/conversation-presentation";
import { colors, fontVariants } from "@/theme";

/** Papel da linha quando ela seleciona: vários colegas ou um só. */
export const COLLEAGUE_SELECTION = Object.freeze({
  MULTIPLE: "checkbox",
  SINGLE: "radio",
});

/**
 * Colega no resultado da busca (CHAT 22.04, 22.07 e 22.23) ou na escolha do
 * novo dono (CHAT 22.17): foto ou iniciais coloridas, nome e, abaixo, o cargo e a
 * propriedade. Nunca telefone nem e-mail (DEC-003 q3).
 *
 * Sem `selected`, a linha abre a conversa com o colega (nova conversa). Com
 * `selected`, ela marca e desmarca o colega: `selection` diz se a escolha é de
 * vários (`MULTIPLE`, caixa quadrada) ou de um só (`SINGLE`, botão de opção).
 *
 * `disabled` bloqueia o toque enquanto outra ação corre ou sem conexão;
 * `busy` marca a linha do colega cuja conversa está abrindo. `note` troca o
 * cargo por um aviso e apaga a linha, como "Já participa do grupo" (CHAT
 * 22.23). `isLast` tira a divisória da última linha do cartão.
 *
 * `tag` mostra uma etiqueta ao lado do nome e o cadeado no lugar da seta, como
 * "Contato pela liderança" da pessoa de perfil restrito (SPEC-023, CHAT 23.14);
 * o toque continua chamando `onPress`.
 *
 * `presence` (SPEC-027, CHAT 27.03): `"online"` ou `"away"` mostra a bolinha na
 * foto e "Online" ou "Ausente" no lugar da seta, na linha que abre a conversa;
 * `null` mantém a seta, sem indicador.
 */
export default function ColleagueRow({
  profile,
  onPress,
  disabled = false,
  busy = false,
  selected,
  selection = COLLEAGUE_SELECTION.MULTIPLE,
  note,
  isLast = false,
  accessibilityHint,
  tag,
  presence = null,
}) {
  const { name, detail, avatar } = describeColleague(profile);
  const isSelectable = typeof selected === "boolean";
  const isLocked = Boolean(note);
  const presenceLabel = !isSelectable && !tag && !isLocked ? PRESENCE_LABEL[presence] : undefined;
  const hint =
    accessibilityHint ??
    (isSelectable
      ? selected
        ? "Retira este colega da seleção"
        : "Escolhe este colega"
      : "Abre a conversa com este colega");

  return (
    <Pressable
      accessibilityHint={isLocked ? undefined : hint}
      accessibilityLabel={
        isLocked
          ? `${name}, ${note}`
          : [colleagueAccessibilityLabel(profile), tag, presenceLabel].filter(Boolean).join(", ")
      }
      accessibilityRole={isSelectable ? selection : "button"}
      accessibilityState={
        isSelectable ? { disabled: disabled || isLocked, checked: selected } : { disabled, busy }
      }
      disabled={disabled || isLocked}
      onPress={() => onPress?.(profile)}
      style={({ pressed }) => [
        styles.row,
        !isLast && rowDivider,
        pressed && styles.pressed,
        ((disabled && !busy) || isLocked) && styles.disabled,
      ]}
    >
      <View>
        <Avatar colored name={avatar.name} size={48} uri={avatar.uri} />
        <AvatarPresenceDot presence={presenceLabel ? presence : null} size={48} />
      </View>
      <View style={styles.texts}>
        <View style={styles.nameLine}>
          <Text numberOfLines={1} style={styles.name}>
            {name}
          </Text>
          {tag ? (
            <View style={styles.tag}>
              <Text numberOfLines={1} style={styles.tagText}>
                {tag}
              </Text>
            </View>
          ) : null}
        </View>
        {note || detail ? (
          <Text numberOfLines={2} style={styles.detail}>
            {note || detail}
          </Text>
        ) : null}
      </View>
      {isLocked ? null : tag ? (
        <Icon color={colors.status.warningText} name="lock" size={20} />
      ) : isSelectable ? (
        <SelectionMark
          checked={selected}
          single={selection === COLLEAGUE_SELECTION.SINGLE}
        />
      ) : presenceLabel ? (
        <PresenceIndicator presence={presence} />
      ) : (
        <Icon color={colors.palette.grey[400]} name="chevron-right" size={20} />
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
  },
  pressed: { opacity: 0.72 },
  disabled: { opacity: 0.5 },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  nameLine: { flexDirection: "row", alignItems: "center", gap: 6 },
  name: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    color: colors.palette.grey[900],
  },
  // Medidas do CHAT 23.14: maior que isso, o selo toma o espaço do nome.
  tag: {
    flexShrink: 0,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 12,
    backgroundColor: colors.status.warningBackground,
  },
  tagText: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.semiBold,
    color: colors.status.warningText,
  },
  detail: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
