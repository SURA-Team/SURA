import { Pressable, StyleSheet, Text, View } from "react-native";
import AvatarStack from "@/components/ui/AvatarStack";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  COLLABORATORS_UNAVAILABLE,
  formatCollaboratorsCount,
  formatDocument,
  getPropertyStatusPresentation,
} from "@/features/properties/property-presentation";
import { colors, fontVariants, typography } from "@/theme";

// O contrato não diz quem são os colaboradores na listagem, só quantos: os
// avatares do PROP 01 ficam como marcação visual, sem iniciais.
function decorativePeople(count) {
  return Array.from({ length: Math.min(count, 2) }, (_, index) => ({ id: index }));
}

/**
 * Cartão de uma propriedade na listagem (PROP 01). Tocar abre o detalhe.
 *
 * Sem `onEdit`, o lápis não aparece: quem não pode editar não vê o atalho.
 */
export default function PropertyCard({ property, onEdit, onPress }) {
  const status = getPropertyStatusPresentation(property.status);
  const collaboratorsLabel =
    formatCollaboratorsCount(property.collaboratorsCount) ?? COLLABORATORS_UNAVAILABLE;
  const count = property.collaboratorsCount ?? 0;

  // O lápis fica fora da área tocável do cartão: na web, um botão dentro de
  // outro é HTML inválido. Ele é posicionado sobre o rodapé, à direita.
  return (
    <View style={styles.card}>
      <Pressable
        accessibilityHint="Abre os detalhes da propriedade"
        accessibilityLabel={`${property.name}, ${status.label}, ${collaboratorsLabel}`}
        accessibilityRole="button"
        onPress={() => onPress?.(property)}
        style={({ pressed }) => [styles.content, pressed && styles.cardPressed]}
      >
        <View style={styles.header}>
          <View style={styles.identity}>
            <Text numberOfLines={2} style={styles.name}>
              {property.name}
            </Text>
            <Text style={styles.document}>CNPJ: {formatDocument(property.document)}</Text>
          </View>
          <StatusBadge background={status.background} color={status.color} label={status.label} />
        </View>

        <View style={styles.divider} />

        <View style={[styles.team, onEdit && styles.teamWithEdit]}>
          <AvatarStack people={decorativePeople(count)} />
          <Text style={styles.teamText}>{collaboratorsLabel}</Text>
        </View>
      </Pressable>

      {onEdit ? (
        <Pressable
          accessibilityLabel={`Editar ${property.name}`}
          accessibilityRole="button"
          hitSlop={6}
          onPress={() => onEdit(property)}
          style={({ pressed }) => [styles.editButton, pressed && styles.cardPressed]}
        >
          <Icon color={colors.brand.primary} name="edit" size={14} />
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    shadowColor: "#000000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.04,
    shadowRadius: 6,
    elevation: 1,
  },
  content: { padding: 16, gap: 16 },
  cardPressed: { opacity: 0.84 },
  header: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    gap: 12,
  },
  identity: { flex: 1, minWidth: 0, gap: 4 },
  name: {
    ...typography.h6,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  document: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  team: { minHeight: 32, flexDirection: "row", alignItems: "center", gap: 8 },
  teamWithEdit: { paddingRight: 44 },
  teamText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    flexShrink: 1,
    color: colors.palette.grey[800],
  },
  editButton: {
    position: "absolute",
    right: 16,
    bottom: 16,
    width: 32,
    height: 32,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 8,
    backgroundColor: colors.palette.primary[50],
  },
});
