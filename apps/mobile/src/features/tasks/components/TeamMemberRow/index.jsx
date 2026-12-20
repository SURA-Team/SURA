import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import TeamCounts from "@/features/tasks/components/TeamCounts";
import {
  memberDetailOf,
  openLabelOf,
  overdueLabelOf,
} from "@/features/tasks/team/team-panel-model";
import { colors, fontVariants } from "@/theme";

/**
 * Uma pessoa do Painel da equipe (TAR 38.01 e 38.08): foto ou iniciais, nome, cargo com
 * a propriedade e os números dela, sem posição de ranking (FR-005). O toque abre as
 * tarefas da pessoa.
 *
 * As linhas formam o cartão da lista: `isFirst` e `isLast` fecham as pontas, e a lista
 * só monta as que aparecem.
 */
export default function TeamMemberRow({ member, onPress, isFirst = false, isLast = false }) {
  const detail = memberDetailOf(member);
  const accessibilityLabel = [member.name, detail, openLabelOf(member), overdueLabelOf(member)].join(
    ", ",
  );

  return (
    <View style={[styles.card, isFirst && styles.cardTop, isLast && styles.cardBottom]}>
      {isFirst ? null : <View style={styles.divider} />}
      <Pressable
        accessibilityHint="Abre as tarefas da pessoa"
        accessibilityLabel={accessibilityLabel}
        accessibilityRole="button"
        onPress={() => onPress(member)}
        style={({ pressed }) => [styles.row, pressed && styles.pressed]}
      >
        <Avatar colored name={member.name} size={48} uri={member.photoUrl} />
        <View style={styles.texts}>
          <Text numberOfLines={1} style={styles.name}>
            {member.name}
          </Text>
          <Text numberOfLines={1} style={styles.detail}>
            {detail}
          </Text>
          <TeamCounts member={member} style={styles.counts} />
        </View>
        <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
      </Pressable>
    </View>
  );
}

const CARD_BORDER = colors.palette.grey[200];

const styles = StyleSheet.create({
  card: {
    paddingHorizontal: 16,
    borderLeftWidth: 1,
    borderRightWidth: 1,
    borderColor: CARD_BORDER,
    backgroundColor: colors.surface.default,
  },
  cardTop: {
    paddingTop: 4,
    borderTopWidth: 1,
    borderTopLeftRadius: 16,
    borderTopRightRadius: 16,
  },
  cardBottom: {
    paddingBottom: 4,
    borderBottomWidth: 1,
    borderBottomLeftRadius: 16,
    borderBottomRightRadius: 16,
  },
  divider: { height: 1, backgroundColor: CARD_BORDER },
  row: { paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  detail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  counts: { paddingTop: 4 },
  pressed: { opacity: 0.72 },
});
