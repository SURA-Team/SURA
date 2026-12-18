import { Pressable, StyleSheet, Text, View } from "react-native";
import { avatarColor } from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  describeJobAndSector,
  getDisplayName,
  getInitials,
  getUserListBadge,
} from "@/features/users/user-presentation";
import { USER_STATUS } from "@/services/users/users-service";
import { colors, fontVariants } from "@/theme";

/**
 * Um usuário na lista (USR 15.01 a 15.03): iniciais, nome, "Cargo · Setor",
 * situação e propriedade. Sem nome, aparece o e-mail, no avatar cinza. O inativo
 * não tem vínculo (`RN-USER-82`): fica só com o nome e a situação.
 */
export default function UserCard({ user, onPress }) {
  const name = getDisplayName(user);
  const jobAndSector = describeJobAndSector(user);
  const badge = getUserListBadge(user.status);
  const property = user.officialLink?.property?.name;
  const avatarBackground = user.name ? avatarColor(user.name) : colors.palette.grey[500];

  return (
    <Pressable
      accessibilityHint="Abre os detalhes do usuário"
      accessibilityLabel={[name, jobAndSector, badge.label, property].filter(Boolean).join(", ")}
      accessibilityRole="button"
      onPress={() => onPress?.(user)}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <View style={[styles.avatar, { backgroundColor: avatarBackground }]}>
        <Text style={styles.initials}>{getInitials(user)}</Text>
      </View>
      <View style={styles.texts}>
        <Text
          numberOfLines={1}
          style={[styles.name, user.status === USER_STATUS.INACTIVE && styles.nameInactive]}
        >
          {name}
        </Text>
        {jobAndSector ? (
          <Text numberOfLines={2} style={styles.meta}>
            {jobAndSector}
          </Text>
        ) : null}
        <View style={styles.situation}>
          <StatusBadge
            background={badge.background}
            color={badge.color}
            label={badge.label}
            style={styles.badge}
            textStyle={styles.badgeText}
          />
          {property ? (
            <Text numberOfLines={1} style={styles.property}>
              {property}
            </Text>
          ) : null}
        </View>
      </View>
      <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  pressed: { opacity: 0.72 },
  avatar: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 20,
  },
  initials: {
    ...fontVariants.inter.semiBold,
    fontSize: 18,
    lineHeight: 24,
    color: colors.text.onBrand,
  },
  texts: { flex: 1, minWidth: 0, gap: 4 },
  name: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 22,
    color: colors.palette.grey[900],
  },
  nameInactive: { color: colors.palette.grey[500] },
  meta: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  situation: { flexDirection: "row", alignItems: "center", gap: 8 },
  badge: { minHeight: 0, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  badgeText: { fontSize: 11, lineHeight: 16 },
  property: {
    ...fontVariants.inter.regular,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
});
