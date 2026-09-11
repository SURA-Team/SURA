import { StyleSheet, Text, View } from "react-native";
import Button, {
  BUTTON_CONTENTS,
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import { colors, fontVariants, shadows, typography } from "@/theme";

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
        <Button
          accessibilityLabel={`Editar ${property.name}`}
          buttonStyle={BUTTON_STYLES.CLEAR}
          content={BUTTON_CONTENTS.ICON_ONLY}
          hitSlop={8}
          iconColor={colors.brand.primary}
          iconLeft="edit"
          iconSize={14}
          onPress={() => onEdit?.(property)}
          size={BUTTON_SIZES.SMALL}
          style={styles.editButton}
        />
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
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  headerRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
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
    paddingHorizontal: 10,
    borderRadius: 12,
    alignItems: "center",
    justifyContent: "center",
  },
  statusText: { ...typography.small, ...fontVariants.inter.semiBold },
  divider: { height: 1, marginVertical: 13, backgroundColor: colors.border.subtle },
  footerRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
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
  // O `Button` só tem alturas fixas por tamanho, e nenhuma é a deste botão. As
  // medidas do card vêm daqui; `alignSelf` desfaz o `flex-start` que o tamanho
  // ícone-só aplica, para o botão continuar centralizado na linha.
  editButton: {
    alignSelf: "center",
    width: 34,
    height: 34,
    borderRadius: 9,
    backgroundColor: colors.surface.tintAlt,
  },
});
