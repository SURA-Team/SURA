import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import { rowDivider, SelectionMark } from "@/features/chat/components/ChatParts";
import PresenceIndicator, { PRESENCE_LABEL } from "@/features/chat/components/PresenceIndicator";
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
 * `presence` (SPEC-027, CHAT 27.03): `"online"` ou `"away"` mostra "Online" ou
 * "Ausente" no lugar da seta, na linha que abre a conversa; `null` mantém a
 * seta, sem indicador.
 *
 * `variant="frame"` segue a linha do TAR 35.11: avatar colorido de 48, nome em 16 e
 * cargo em 13. Sem ele, a linha fica como nas telas do Chat.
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
  variant = "default",
}) {
  const { name, detail, avatar } = describeColleague(profile);
  const isFrame = variant === "frame";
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
      <Avatar colored={isFrame} name={avatar.name} size={isFrame ? 48 : 44} uri={avatar.uri} />
      <View style={styles.texts}>
        <View style={styles.nameLine}>
          <Text numberOfLines={1} style={[styles.name, isFrame && styles.nameFrame]}>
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
          <Text numberOfLines={2} style={[styles.detail, isFrame && styles.detailFrame]}>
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
        <Icon color={colors.icon.faint} name="chevron-right" size={18} />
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
  nameLine: { flexDirection: "row", alignItems: "center", gap: 8 },
  name: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    color: colors.text.primary,
  },
  nameFrame: { fontSize: 16, lineHeight: 23, color: colors.palette.grey[900] },
  tag: {
    flexShrink: 0,
    paddingHorizontal: 10,
    paddingVertical: 3,
    borderRadius: 12,
    backgroundColor: colors.status.warningBackground,
  },
  tagText: {
    fontSize: 12,
    lineHeight: 16,
    ...fontVariants.inter.semiBold,
    color: colors.status.warningText,
  },
  detail: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  detailFrame: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
});
