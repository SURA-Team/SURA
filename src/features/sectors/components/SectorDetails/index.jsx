import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import LabeledValue from "@/components/ui/LabeledValue";
import StatTile, { STAT_TILE_VARIANTS } from "@/components/ui/StatTile";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  formatCollaboratorsCount,
  getSectorPresenceLabel,
  getSectorStatusPresentation,
  getSectorTypeLabel,
} from "@/features/sectors/sector-presentation";
import { SECTOR_STATUS } from "@/services/sectors/sectors-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

function PropertiesSection({ properties, onOpenProperty }) {
  if (properties.state === "loading") {
    return <Text style={styles.mutedText}>Carregando</Text>;
  }

  if (properties.state === "unavailable") {
    return (
      <Text style={styles.mutedText}>
        Não foi possível carregar as propriedades. Tente novamente em alguns instantes.
      </Text>
    );
  }

  if (properties.state === "forbidden") {
    return (
      <Text style={styles.mutedText}>
        Seu perfil não permite ver as propriedades deste setor.
      </Text>
    );
  }

  if (properties.items.length === 0) {
    return <Text style={styles.mutedText}>O setor ainda não está ativo em nenhuma propriedade.</Text>;
  }

  return (
    <View style={styles.propertyList}>
      {properties.items.map((property) => (
        <Pressable
          accessibilityHint="Abre o detalhe da propriedade"
          accessibilityRole="button"
          key={property.id}
          onPress={() => onOpenProperty(property)}
          style={({ pressed }) => [styles.propertyRow, pressed && styles.pressed]}
        >
          <Text numberOfLines={1} style={styles.propertyName}>
            {property.name}
          </Text>
          {property.city ? (
            <Text numberOfLines={1} style={styles.propertyMeta}>
              {[property.city, property.stateCode].filter(Boolean).join(" - ")}
            </Text>
          ) : null}
        </Pressable>
      ))}
    </View>
  );
}

/**
 * Detalhe do setor (SET 03; seção 6.3 da especificação de UX/UI).
 *
 * Mostra as propriedades em que o setor está ativo (RN-ORG-166). O código
 * interno não aparece (RN-ORG-66). "Responsáveis por hotel" e "Cargos do
 * setor" (SET 03.3) ficam de fora: o contrato não tem os responsáveis, e a
 * lista de cargos do setor é do menu Vínculos (TASK-DOC-043).
 *
 * PENDENTE na especificação (seções 6.3 e 11): os botões de editar e inativar
 * não têm frame no detalhe; ficam no resumo, como no detalhe da propriedade.
 *
 * @param {{ state: string, items?: object[] }} properties propriedades do
 *   setor: `loading`, `ready`, `forbidden` ou `unavailable`.
 */
export default function SectorDetails({
  sector,
  properties,
  canManage,
  onEdit,
  onInactivate,
  onOpenProperty,
}) {
  const status = getSectorStatusPresentation(sector.status);
  const isInactive = sector.status === SECTOR_STATUS.INACTIVE;

  return (
    <View style={styles.container}>
      <View style={styles.summaryCard}>
        <View style={styles.nameRow}>
          <Text accessibilityRole="header" style={styles.name}>
            {sector.name}
          </Text>
          <StatusBadge background={status.background} color={status.color} label={status.label} />
        </View>
        <Text style={styles.meta}>{getSectorTypeLabel(sector.type)}</Text>

        <View style={styles.tiles}>
          <StatTile
            label="Presente em"
            style={styles.presenceTile}
            value={getSectorPresenceLabel(sector.presence)}
            variant={STAT_TILE_VARIANTS.COMPACT}
          />
          <StatTile
            label="Hotéis/sedes"
            style={styles.tile}
            value={sector.propertiesCount}
            variant={STAT_TILE_VARIANTS.COMPACT}
          />
          {typeof sector.collaboratorsCount === "number" ? (
            <StatTile
              label="Colaboradores"
              style={styles.tile}
              value={sector.collaboratorsCount}
              variant={STAT_TILE_VARIANTS.COMPACT}
            />
          ) : null}
        </View>

        {canManage ? (
          <View style={styles.actions}>
            {!isInactive ? (
              <Button
                accessibilityHint="Pede confirmação antes de inativar"
                buttonStyle={BUTTON_STYLES.OUTLINE}
                iconColor={colors.palette.red[700]}
                iconLeft="minus-circle"
                iconSize={16}
                label="Inativar"
                onPress={onInactivate}
                size={BUTTON_SIZES.MEDIUM}
                style={[styles.actionButton, styles.inactivateButton]}
                textStyle={[styles.actionText, styles.inactivateText]}
              />
            ) : null}
            <Button
              iconLeft="edit"
              iconSize={16}
              label="Editar"
              onPress={onEdit}
              size={BUTTON_SIZES.MEDIUM}
              style={styles.actionButton}
              textStyle={styles.actionText}
            />
          </View>
        ) : null}
      </View>

      <Card elevated title="Informações do setor">
        <LabeledValue label="Tipo do setor" value={getSectorTypeLabel(sector.type)} />
        <LabeledValue label="Situação" value={status.label} />
        {typeof sector.collaboratorsCount === "number" ? (
          <LabeledValue
            label="Colaboradores"
            value={formatCollaboratorsCount(sector.collaboratorsCount)}
          />
        ) : null}
      </Card>

      <Card
        description="Hotéis e sedes em que o setor está ativo."
        elevated
        title="Propriedades do setor"
      >
        <PropertiesSection onOpenProperty={onOpenProperty} properties={properties} />
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  summaryCard: {
    padding: 15,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 17,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  nameRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  name: {
    ...typography.h4,
    ...fontVariants.inter.bold,
    flex: 1,
    color: colors.palette.grey[900],
  },
  meta: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[800],
  },
  tiles: { flexDirection: "row", gap: 6 },
  presenceTile: { flex: 1.4 },
  tile: { flex: 1 },
  actions: { paddingTop: 4, flexDirection: "row", gap: 10 },
  actionButton: { flex: 1, height: 44, borderRadius: 8, paddingHorizontal: 16 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  inactivateButton: { borderColor: colors.palette.red[700] },
  inactivateText: { color: colors.palette.red[900] },
  propertyList: { gap: 8 },
  propertyRow: {
    paddingVertical: 10,
    paddingHorizontal: 12,
    gap: 2,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 10,
  },
  pressed: { opacity: 0.7 },
  propertyName: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  propertyMeta: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  mutedText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
