import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "../Icon";

const STATUS_CONFIG = {
  active: { label: "Ativa", background: "#EAF8F0", color: "#267547" },
  review: { label: "Em Análise", background: "#FFF6E4", color: "#8A5A08" },
  inactive: { label: "Inativa", background: "#ECEEF1", color: "#5E6470" },
};

function CollaboratorAvatars({ count }) {
  if (!count) return null;

  return (
    <View accessibilityElementsHidden style={styles.avatars}>
      {["#E3B78C", "#6E8B82", "#8A6B65"].slice(0, Math.min(count, 3)).map((color, index) => (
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
          <Icon color="#5147D8" name="edit" size={19} />
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    minHeight: 134,
    padding: 15,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: "#DFE1E8",
    backgroundColor: "#FFFFFF",
    shadowColor: "#17122E",
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.05,
    shadowRadius: 8,
    elevation: 2,
  },
  headerRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
  },
  identity: { flex: 1, minWidth: 0 },
  name: {
    color: "#202534",
    fontFamily: "Inter_700Bold",
    fontSize: 16,
    lineHeight: 21,
  },
  document: {
    marginTop: 2,
    color: "#74778A",
    fontFamily: "Inter_400Regular",
    fontSize: 12,
    lineHeight: 17,
  },
  status: {
    minHeight: 22,
    paddingHorizontal: 11,
    borderRadius: 11,
    alignItems: "center",
    justifyContent: "center",
  },
  statusText: { fontFamily: "Inter_600SemiBold", fontSize: 11 },
  divider: { height: 1, marginVertical: 13, backgroundColor: "#E1E2E7" },
  footerRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  collaborators: { flex: 1, flexDirection: "row", alignItems: "center", gap: 9 },
  collaboratorsText: { color: "#6D7182", fontFamily: "Inter_400Regular", fontSize: 13 },
  avatars: { flexDirection: "row", paddingLeft: 1 },
  avatar: {
    width: 22,
    height: 22,
    borderRadius: 11,
    borderWidth: 2,
    borderColor: "#FFFFFF",
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: { color: "#FFFFFF", fontFamily: "Inter_700Bold", fontSize: 8 },
  editButton: {
    width: 34,
    height: 34,
    borderRadius: 9,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#F0EFFF",
  },
  pressed: { opacity: 0.7, transform: [{ scale: 0.96 }] },
});
