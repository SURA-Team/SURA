import { Pressable, StyleSheet, Text, useWindowDimensions, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatTile, { STAT_TILE_VARIANTS } from "@/components/ui/StatTile";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  getSectorPresenceLabel,
  getSectorStatusPresentation,
} from "@/features/sectors/sector-presentation";
import { SECTOR_STATUS } from "@/services/sectors/sectors-service";
import { colors, fontVariants } from "@/theme";

// Largura de cada caixa com o rótulo inteiro. Na tela de 390 as três ficam
// iguais, como no frame; na de 360 ainda cabem na mesma linha.
const TILE_MIN_WIDTHS = Object.freeze({ presence: 87, properties: 90, collaborators: 98 });

// Selo "Ativo" na lista (SET 06.01), nas cores da lista de propriedades.
const ACTIVE_BADGE_COLORS = Object.freeze({
  background: colors.wireframe.badgeActiveSurface,
  color: colors.wireframe.badgeActiveText,
});

/**
 * Cartão da lista de setores (SET 06.01). Tocar nele abre o detalhe, indicado
 * pela seta. O código interno não vai para a tela (RN-ORG-66).
 */
export default function SectorCard({ sector, onPress }) {
  const { fontScale } = useWindowDimensions();
  const status = getSectorStatusPresentation(sector.status);
  const tiles = [
    { key: "presence", label: "Presente em", value: getSectorPresenceLabel(sector.presence) },
    { key: "properties", label: "Hotéis/sedes", value: sector.propertiesCount },
    // DEC-029 q4 (item 6 do plano da SPEC-006): sem o Serviço de Usuários, a
    // contagem vem nula e o indicador some (D8).
    ...(typeof sector.collaboratorsCount === "number"
      ? [{ key: "collaborators", label: "Colaboradores", value: sector.collaboratorsCount }]
      : []),
  ];

  return (
    <Pressable
      accessibilityHint="Abre os detalhes do setor"
      accessibilityLabel={[
        sector.name,
        status.label,
        ...tiles.map(({ label, value }) => `${label}: ${value}`),
      ].join(", ")}
      accessibilityRole="button"
      onPress={() => onPress?.(sector)}
      style={({ pressed }) => [styles.card, pressed && styles.cardPressed]}
    >
      <View style={styles.headerRow}>
        <View style={styles.thumbnail}>
          <Icon color={colors.brand.primary} name="list" size={20} />
        </View>
        <Text numberOfLines={2} style={styles.name}>
          {sector.name}
        </Text>
        <StatusBadge
          background={status.background}
          color={status.color}
          label={status.label}
          {...(sector.status === SECTOR_STATUS.ACTIVE ? ACTIVE_BADGE_COLORS : null)}
          style={styles.badge}
          textStyle={styles.badgeText}
        />
        <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
      </View>

      {/* O rótulo do cartão já diz os números ao leitor de tela. */}
      <View importantForAccessibility="no-hide-descendants" style={styles.tiles}>
        {tiles.map(({ key, label, value }) => (
          <StatTile
            key={key}
            label={label}
            // Com a letra do sistema maior, a caixa que não cabe passa para baixo.
            style={[styles.tile, { minWidth: TILE_MIN_WIDTHS[key] * Math.max(fontScale, 1) }]}
            value={value}
            variant={STAT_TILE_VARIANTS.COMPACT}
          />
        ))}
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  cardPressed: { opacity: 0.84 },
  headerRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  thumbnail: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  name: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  badge: { minHeight: 20, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  badgeText: { fontSize: 11, lineHeight: 16 },
  tiles: { flexDirection: "row", flexWrap: "wrap", alignItems: "flex-start", gap: 8 },
  tile: { flexGrow: 1, flexBasis: 0 },
});
