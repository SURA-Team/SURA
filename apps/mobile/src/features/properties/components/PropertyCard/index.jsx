import { Pressable, StyleSheet, Text, View } from "react-native";
import AvatarStack from "@/components/ui/AvatarStack";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  describePrimaryManager,
  formatCollaboratorsCount,
  formatDocument,
  getPropertyStatusPresentation,
} from "@/features/properties/property-presentation";
import { PROPERTY_STATUS } from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

// Texto do card sem o Serviço de Usuários (PROP 11.03).
const CARD_UNAVAILABLE_LABEL = "Colaboradores indisponíveis";

/**
 * Cartão de uma propriedade na listagem (PROP 01, TASK-ORG-029). Tocar no
 * cartão abre o detalhe, indicado pela seta. A edição fica no detalhe: o
 * frame revisado não tem o lápis no cartão.
 *
 * A propriedade inativa aparece esmaecida.
 *
 * Entre o nome e o CNPJ, o responsável principal (SPEC-013, FR-005; PROP
 * 13.10), no mesmo estilo da linha do CNPJ. Sem responsáveis ou sem o nome do
 * principal, a linha é omitida.
 */
export default function PropertyCard({ property, onPress }) {
  const status = getPropertyStatusPresentation(property.status);
  const isInactive = property.status === PROPERTY_STATUS.INACTIVE;
  const countLabel = formatCollaboratorsCount(property.collaboratorsCount);
  const collaboratorsLabel = countLabel ?? CARD_UNAVAILABLE_LABEL;
  const primaryManagerLine = describePrimaryManager(property);

  return (
    <Pressable
      accessibilityHint="Abre os detalhes da propriedade"
      accessibilityLabel={[property.name, status.label, collaboratorsLabel, primaryManagerLine]
        .filter(Boolean)
        .join(", ")}
      accessibilityRole="button"
      onPress={() => onPress?.(property)}
      style={({ pressed }) => [
        styles.card,
        isInactive && styles.cardInactive,
        pressed && styles.cardPressed,
      ]}
    >
      <View style={styles.header}>
        <View style={[styles.identity, isInactive && styles.faded]}>
          <Text numberOfLines={2} style={styles.name}>
            {property.name}
          </Text>
          {primaryManagerLine ? (
            <Text numberOfLines={1} style={styles.document}>
              {primaryManagerLine}
            </Text>
          ) : null}
          <Text style={styles.document}>CNPJ: {formatDocument(property.document)}</Text>
        </View>
        <View style={styles.chevron}>
          <Icon color={colors.brand.primary} name="chevron-right" size={20} />
        </View>
      </View>

      <View style={styles.divider} />

      <View style={styles.footer}>
        <View style={[styles.team, isInactive && styles.faded]}>
          {countLabel ? (
            // Só quem pode consultar os usuários recebe as prévias (FR-017).
            <AvatarStack colored max={3} people={property.collaboratorPreviews} size={32} />
          ) : (
            <Icon color={colors.status.warningText} name="alert-circle" size={16} />
          )}
          <Text style={[styles.teamText, !countLabel && styles.teamUnavailable]}>
            {collaboratorsLabel}
          </Text>
        </View>
        <StatusBadge background={status.background} color={status.color} label={status.label} />
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 16,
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
  cardInactive: { backgroundColor: colors.surface.inactive },
  cardPressed: { opacity: 0.84 },
  faded: { opacity: 0.6 },
  header: {
    flexDirection: "row",
    alignItems: "center",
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
  // Área de toque de 44 px em volta da seta de 20 px, como no frame.
  chevron: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  footer: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  team: { flexShrink: 1, minHeight: 24, flexDirection: "row", alignItems: "center", gap: 8 },
  teamText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    flexShrink: 1,
    color: colors.palette.grey[800],
  },
  teamUnavailable: { color: colors.status.warningText },
});
