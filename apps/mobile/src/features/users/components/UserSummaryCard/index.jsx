import { StyleSheet, Text, View } from "react-native";
import { avatarColor } from "@/components/ui/Avatar";
import { getDisplayName, getInitials } from "@/features/users/user-presentation";
import { colors, fontVariants } from "@/theme";

/**
 * Quem sofre a ação, no topo do formulário: iniciais, nome e uma linha de
 * detalhe (USR 15.44 e 16.04).
 *
 * @param {string} meta situação e o que mais a tela mostrar.
 */
export default function UserSummaryCard({ user, meta }) {
  return (
    <View style={styles.card}>
      <View
        accessibilityElementsHidden
        importantForAccessibility="no-hide-descendants"
        style={[
          styles.avatar,
          { backgroundColor: user.name ? avatarColor(user.name) : colors.palette.grey[500] },
        ]}
      >
        <Text style={styles.initials}>{getInitials(user)}</Text>
      </View>
      <View style={styles.texts}>
        <Text style={styles.name}>{getDisplayName(user)}</Text>
        <Text style={styles.meta}>{meta}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    paddingHorizontal: 14,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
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
    lineHeight: 28,
    color: colors.text.onBrand,
  },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.brand.deep,
  },
  meta: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
});
