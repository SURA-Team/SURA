import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import {
  getSectorStatusPresentation,
  getSectorTypeLabel,
} from "@/features/sectors/sector-presentation";
import { colors, fontVariants } from "@/theme";

/**
 * Cartão lilás no topo da edição (SET 06.49): nome, tipo e situação do setor
 * como estão salvos, e não o que está sendo digitado.
 */
export default function SectorEditSummary({ sector }) {
  return (
    <View style={styles.card}>
      <View style={styles.thumbnail}>
        <Icon color={colors.brand.primary} name="building" size={20} />
      </View>
      <View style={styles.texts}>
        <Text style={styles.name}>{sector.name}</Text>
        <Text style={styles.meta}>
          {`${getSectorTypeLabel(sector.type)} • ${getSectorStatusPresentation(sector.status).label}`}
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  thumbnail: {
    width: 40,
    height: 40,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.surface.default,
  },
  texts: { flex: 1, gap: 2 },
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
