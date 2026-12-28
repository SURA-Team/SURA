import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import { describeColleague } from "@/features/chat/conversation-presentation";
import { MENTION_EVERYONE_LABEL } from "@/features/chat/mention-model";
import { CONVERSATION_TYPE } from "@/services/chat/chat-types";
import { colors, fontVariants } from "@/theme";

// Textos dos frames CHAT 30.07 e 30.09.
export const MENTION_EMPTY_TEXT =
  "Ninguém com esse nome nesta conversa. Você só pode mencionar quem participa dela.";
export const MENTION_EVERYONE_BLOCKED_TEXT = "Só quem pode escrever no canal usa @todos.";

/** "Notifica os 4 participantes do grupo" (CHAT 30.06). */
export function everyoneDetailOf(totalItems, conversationType) {
  const where = conversationType === CONVERSATION_TYPE.CHANNEL ? "do canal" : "do grupo";

  return `Notifica os ${totalItems} participantes ${where}`;
}

function PersonRow({ participant, onSelect, divider }) {
  const { name, detail, avatar } = describeColleague(participant.profile);
  const label = [name, detail].filter(Boolean).join(", ");

  return (
    <Pressable
      accessibilityLabel={`Mencionar ${label}`}
      accessibilityRole="button"
      onPress={() => onSelect({ type: "user", userId: participant.profile.id, name: participant.profile.name })}
      style={({ pressed }) => [styles.row, divider && styles.divider, pressed && styles.pressed]}
    >
      <Avatar colored name={avatar.name} size={40} uri={avatar.uri} />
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
    </Pressable>
  );
}

/**
 * Lista de menções acima do campo de escrever (SPEC-030, T039).
 *
 * - CHAT 30.06: quem participa, com avatar, nome, cargo e propriedade, e, em
 *   grupo e no canal de quem publica, a linha "@todos" com quantos são
 *   notificados.
 * - CHAT 30.07: ninguém com o nome digitado, com o aviso de que só quem
 *   participa pode ser mencionado.
 * - CHAT 30.09: no canal, para quem não publica, a nota no lugar de "@todos".
 *
 * Enquanto os participantes carregam, ou se a busca falha, a lista não
 * aparece: o frame não desenha esses estados, e o texto segue como escrito.
 *
 * @param {{ people: object[], everyone: boolean, everyoneBlocked: boolean }} props.suggestions
 * @param {number} props.totalItems quantos participam hoje.
 * @param {string} props.conversationType
 * @param {(target: { type: string, userId?: string, name?: string }) => void} props.onSelect
 */
export default function MentionList({ suggestions, totalItems, conversationType, onSelect }) {
  const { people, everyone, everyoneBlocked } = suggestions;
  const isEmpty = people.length === 0 && !everyone;

  if (isEmpty && !everyoneBlocked) {
    return (
      <View accessibilityLiveRegion="polite" style={[styles.card, styles.empty]}>
        <Icon color={colors.palette.grey[500]} name="search" size={18} />
        <Text style={styles.emptyText}>{MENTION_EMPTY_TEXT}</Text>
      </View>
    );
  }

  return (
    <View accessibilityLabel="Sugestões de menção" style={styles.card}>
      <ScrollView keyboardShouldPersistTaps="always" style={styles.scroll}>
        {people.map((participant, index) => (
          <PersonRow
            divider={index > 0}
            key={participant.profile.id}
            onSelect={onSelect}
            participant={participant}
          />
        ))}
        {everyone ? (
          <Pressable
            accessibilityLabel={`Mencionar todos. ${everyoneDetailOf(totalItems, conversationType)}`}
            accessibilityRole="button"
            onPress={() => onSelect({ type: "everyone" })}
            style={({ pressed }) => [styles.row, people.length > 0 && styles.divider, pressed && styles.pressed]}
          >
            <View style={styles.everyoneIcon}>
              <Text style={styles.everyoneAt}>@</Text>
            </View>
            <View style={styles.texts}>
              <Text style={styles.name}>{MENTION_EVERYONE_LABEL}</Text>
              <Text numberOfLines={1} style={styles.detail}>
                {everyoneDetailOf(totalItems, conversationType)}
              </Text>
            </View>
          </Pressable>
        ) : null}
        {everyoneBlocked ? (
          <View style={styles.note}>
            <Icon color={colors.palette.grey[500]} name="info" size={14} />
            <Text style={styles.noteText}>{MENTION_EVERYONE_BLOCKED_TEXT}</Text>
          </View>
        ) : null}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    paddingHorizontal: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
    shadowColor: colors.palette.primary[900],
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.12,
    shadowRadius: 12,
    elevation: 4,
  },
  // Até 4 linhas sem rolagem; a partir daí, a lista rola.
  scroll: { maxHeight: 260 },
  row: { minHeight: 60, flexDirection: "row", alignItems: "center", gap: 10, paddingVertical: 10 },
  divider: { borderTopWidth: 1, borderTopColor: colors.border.subtle },
  pressed: { opacity: 0.7 },
  texts: { flex: 1 },
  name: { fontSize: 15, lineHeight: 21, ...fontVariants.inter.semiBold, color: colors.palette.grey[900] },
  detail: { fontSize: 13, lineHeight: 19, ...fontVariants.inter.regular, color: colors.palette.grey[500] },
  everyoneIcon: {
    width: 28,
    height: 28,
    marginHorizontal: 6,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 8,
    backgroundColor: colors.palette.primary[50],
  },
  everyoneAt: { fontSize: 14, lineHeight: 18, ...fontVariants.inter.semiBold, color: colors.palette.primary[600] },
  note: { flexDirection: "row", alignItems: "center", gap: 6, paddingTop: 4, paddingBottom: 12 },
  noteText: { flex: 1, fontSize: 12, lineHeight: 17, ...fontVariants.inter.regular, color: colors.palette.grey[500] },
  empty: { flexDirection: "row", alignItems: "center", gap: 10, paddingVertical: 14 },
  emptyText: { flex: 1, fontSize: 13, lineHeight: 19, ...fontVariants.inter.regular, color: colors.palette.grey[500] },
});
