import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, radii, shadows, spacing, typography } from "@/theme";

const STATUS_CONFIG = {
  active: {
    label: "Ativa",
    background: colors.status.successBackground,
    color: colors.status.successText,
  },
  review: {
    label: "Em Análise",
    background: colors.status.warningBackground,
    color: colors.status.warningText,
  },
  inactive: {
    label: "Inativa",
    background: colors.status.neutralBackground,
    color: colors.status.neutralText,
  },
};

function CollaboratorAvatars({ count }) {
  if (!count) return null;

  return (
    <View accessibilityElementsHidden style={styles.avatars}>
      {colors.avatarPalette.slice(0, Math.min(count, 3)).map((color, index) => (
        <View
          key={color}
          style={[
            styles.avatar,
            { backgroundColor: color, marginLeft: index === 0 ? 0 : -7 },
          ]}
        >
          <Text style={styles.avatarText}>{String.fromCharCode(65 + index)}</Text>
        </View>
      ))}
    </View>
  );
}

export default function PropertyCard({ property, onEdit }) {
  const status = STATUS_CONFIG[property.status] ?? STATUS_CONFIG.inactive;
  const collaboratorsLabel = property.collaboratorsCount
    ? `${property.collaboratorsCount} colaborador${property.collaboratorsCount === 1 ? "" : "es"}`
    : "Nenhum colaborador";

  return (
    <View style={styles.card}>
      <View style={styles.headerRow}>
        <View style={styles.identity}>
          <Text numberOfLines={1} style={styles.name}>{property.name}</Text>
          <Text style={styles.document}>CNPJ: {property.document}</Text>
        </View>
        <View style={[styles.status, { backgroundColor: status.background }]}>
          <Text style={[styles.statusText, { color: status.color }]}>{status.label}</Text>
        </View>
      </View>

      <View style={styles.divider} />

      <View style={styles.footerRow}>
        <View style={styles.collaborators}>
          <CollaboratorAvatars count={property.collaboratorsCount} />
          <Text style={styles.collaboratorsText}>{collaboratorsLabel}</Text>
        </View>
        <Pressable
          accessibilityLabel={`Editar ${property.name}`}
          accessibilityRole="button"
          hitSlop={8}
          onPress={() => onEdit?.(property)}
          style={({ pressed }) => [styles.editButton, pressed && styles.pressed]}
        >
          <Icon color={colors.brand.primary} name="edit" size={14} />
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    minHeight: 134,
    padding: 15,
    borderRadius: radii.r17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  headerRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: spacing.smd,
  },
  identity: { flex: 1, minWidth: 0 },
  name: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.primary,
  },
  document: {
    ...typography.small,
    ...fontVariants.inter.regular,
    marginTop: 2,
    color: colors.text.muted,
  },
  status: {
    minHeight: 22,
    paddingHorizontal: spacing.smd,
    borderRadius: radii.r12,
    alignItems: "center",
    justifyContent: "center",
  },
  statusText: { ...typography.small, ...fontVariants.inter.semiBold },
  divider: { height: 1, marginVertical: 13, backgroundColor: colors.border.subtle },
  footerRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: spacing.md,
  },
  collaborators: { flex: 1, flexDirection: "row", alignItems: "center", gap: 9 },
  collaboratorsText: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.subtle },
  avatars: { flexDirection: "row", paddingLeft: 1 },
  avatar: {
    width: 22,
    height: 22,
    borderRadius: 11,
    borderWidth: 2,
    borderColor: colors.surface.default,
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: { ...typography.small, ...fontVariants.inter.bold, color: colors.text.onBrand },
  editButton: {
    width: 34,
    height: 34,
    borderRadius: 9,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.surface.tintAlt,
  },
  pressed: { opacity: 0.7, transform: [{ scale: 0.96 }] },
});
