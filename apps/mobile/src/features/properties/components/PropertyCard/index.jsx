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
import { colors, fontVariants } from "@/theme";

// Texto do card sem o Serviço de Usuários (PROP 11.03).
const CARD_UNAVAILABLE_LABEL = "Colaboradores indisponíveis";

// Cores do selo na lista (PROP 11.01 e 19.01): a de "Inativa" é mais clara que a do detalhe.
const STATUS_BADGE_COLORS = Object.freeze({
  [PROPERTY_STATUS.ACTIVE]: Object.freeze({
    background: colors.wireframe.badgeActiveSurface,
    color: colors.wireframe.badgeActiveText,
  }),
  [PROPERTY_STATUS.INACTIVE]: Object.freeze({
    background: colors.palette.grey[100],
    color: colors.palette.grey[600],
  }),
});

/**
 * Linha de uma propriedade na lista (PROP 11.01, TASK-ORG-029), dentro do
 * cartão único da `PropertyList`. Tocar nela abre o detalhe, indicado pela
 * seta. A edição fica no detalhe: o frame não tem o lápis na lista.
 *
 * A propriedade inativa tem o nome em cinza (PROP 19.01).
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
      style={({ pressed }) => [styles.row, pressed && styles.rowPressed]}
    >
      <View style={styles.thumbnail}>
        <Icon color={colors.brand.primary} name="building" size={20} />
      </View>

      <View style={styles.identity}>
        <View style={styles.heading}>
          <Text numberOfLines={2} style={[styles.name, isInactive && styles.nameInactive]}>
            {property.name}
          </Text>
          <StatusBadge
            {...(STATUS_BADGE_COLORS[property.status] ?? STATUS_BADGE_COLORS[PROPERTY_STATUS.INACTIVE])}
            label={status.label}
            style={styles.badge}
            textStyle={styles.badgeText}
          />
        </View>
        {primaryManagerLine ? (
          <Text numberOfLines={1} style={styles.detail}>
            {primaryManagerLine}
          </Text>
        ) : null}
        <Text style={styles.detail}>CNPJ: {formatDocument(property.document)}</Text>
        <View style={styles.team}>
          {countLabel ? (
            // Só quem pode consultar os usuários recebe as prévias (FR-017).
            <AvatarStack colored max={3} people={property.collaboratorPreviews} size={32} />
          ) : (
            <Icon color={colors.status.warningText} name="alert-circle" size={16} />
          )}
          <Text style={[styles.detail, styles.teamText, !countLabel && styles.teamUnavailable]}>
            {collaboratorsLabel}
          </Text>
        </View>
      </View>

      <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  rowPressed: { opacity: 0.84 },
  thumbnail: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  identity: { flex: 1, minWidth: 0, gap: 4 },
  heading: { flexDirection: "row", alignItems: "center", gap: 6 },
  name: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  nameInactive: { color: colors.palette.grey[500] },
  badge: { minHeight: 20, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  badgeText: { fontSize: 11, lineHeight: 16 },
  detail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  team: { flexDirection: "row", alignItems: "center", gap: 8 },
  teamText: { flexShrink: 1 },
  teamUnavailable: { color: colors.status.warningText },
});
