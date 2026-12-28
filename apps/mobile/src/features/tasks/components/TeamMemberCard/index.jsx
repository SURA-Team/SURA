import { StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import TeamCounts from "@/features/tasks/components/TeamCounts";
import { memberDetailOf } from "@/features/tasks/team/team-panel-model";
import { colors, fontVariants } from "@/theme";

/** A pessoa no topo das tarefas dela (TAR 38.11, 38.12 e 38.16). */
export default function TeamMemberCard({ member }) {
  return (
    <View style={styles.card}>
      <View style={styles.person}>
        <Avatar colored name={member.name} size={56} uri={member.photoUrl} />
        <View style={styles.texts}>
          <Text accessibilityRole="header" style={styles.name}>
            {member.name}
          </Text>
          <Text style={styles.detail}>{memberDetailOf(member)}</Text>
        </View>
      </View>
      <TeamCounts member={member} />
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  person: { flexDirection: "row", alignItems: "center", gap: 12 },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    ...fontVariants.inter.bold,
    fontSize: 18,
    lineHeight: 26,
    color: colors.palette.grey[900],
  },
  detail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
