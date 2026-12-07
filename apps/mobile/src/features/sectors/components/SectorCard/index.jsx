import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import StatTile, { STAT_TILE_VARIANTS } from "@/components/ui/StatTile";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  getSectorPresenceLabel,
  getSectorStatusPresentation,
} from "@/features/sectors/sector-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Card da lista de setores (SET 01). Sem `onPress`, "Ver detalhes" não
 * aparece. O código interno não vai para a tela (RN-ORG-66).
 */
export default function SectorCard({ sector, onPress }) {
  const status = getSectorStatusPresentation(sector.status);

  return (
    <View style={styles.card}>
      <View style={styles.headerRow}>
        <Text numberOfLines={2} style={styles.name}>
          {sector.name}
        </Text>
        <StatusBadge
          background={status.background}
          color={status.color}
          label={status.label}
        />
      </View>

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
        {/* PENDENTE UX/UI (SPEC-006, plano, "Pendências", item 6): sem o
            Serviço de Usuários, a contagem vem nula e o indicador some (D8). */}
        {typeof sector.collaboratorsCount === "number" ? (
          <StatTile
            label="Colaboradores"
            style={styles.tile}
            value={sector.collaboratorsCount}
            variant={STAT_TILE_VARIANTS.COMPACT}
          />
        ) : null}
      </View>

      {onPress ? (
        <Button
          accessibilityLabel={`Ver detalhes de ${sector.name}`}
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label="Ver detalhes"
          onPress={() => onPress(sector)}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.detailsButton}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 15,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 17,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  headerRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 10,
  },
  name: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    flex: 1,
    color: colors.text.primary,
  },
  tiles: { flexDirection: "row", gap: 6 },
  presenceTile: { flex: 1.4 },
  tile: { flex: 1 },
  detailsButton: { borderRadius: 12 },
});
