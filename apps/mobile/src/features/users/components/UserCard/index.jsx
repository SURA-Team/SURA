import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  describeJobAndSector,
  getDisplayName,
  getInitials,
  getUserStatusPresentation,
} from "@/features/users/user-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

/** Cartão de um usuário na lista (USR 01): iniciais, nome, vínculo e situação. */
export default function UserCard({ user, onPress }) {
  const name = getDisplayName(user);
  const jobAndSector = describeJobAndSector(user);
  const status = getUserStatusPresentation(user.status);
  const property = user.officialLink?.property?.name;

  return (
    <Pressable
      accessibilityHint="Abre os detalhes do usuário"
      accessibilityLabel={[name, jobAndSector, status.label, property].filter(Boolean).join(", ")}
      accessibilityRole="button"
      onPress={() => onPress?.(user)}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
    >
      <View style={styles.headerRow}>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>{getInitials(user)}</Text>
        </View>
        <View style={styles.identity}>
          <Text numberOfLines={1} style={styles.name}>
            {name}
          </Text>
          {jobAndSector ? (
            <Text numberOfLines={1} style={styles.meta}>
              {jobAndSector}
            </Text>
          ) : null}
        </View>
        <Icon color={colors.icon.default} name="chevron-right" size={18} />
      </View>

      <View style={styles.footerRow}>
        <StatusBadge
          background={status.background}
          color={status.color}
          label={status.label}
          style={styles.badge}
        />
        {property ? (
          <Text numberOfLines={1} style={styles.property}>
            {property}
          </Text>
        ) : null}
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 15,
    gap: 14,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  pressed: { opacity: 0.84, transform: [{ scale: 0.99 }] },
  headerRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  avatar: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 8,
    backgroundColor: colors.surface.tint,
  },
  avatarText: {
    ...typography.p,
    ...fontVariants.inter.bold,
    color: colors.brand.primary,
  },
  identity: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.primary,
  },
  meta: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  footerRow: { flexDirection: "row", alignItems: "center", gap: 10 },
  badge: { minHeight: 22, paddingVertical: 2 },
  property: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.subtle,
  },
});
