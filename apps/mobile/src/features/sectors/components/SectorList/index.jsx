import { StyleSheet, Text, View } from "react-native";
import SectorCard from "@/features/sectors/components/SectorCard";
import { colors, fontVariants, typography } from "@/theme";

export default function SectorList({ sectors, onPress }) {
  if (sectors.length === 0) {
    return (
      <Text style={styles.emptyText}>
        Nenhum setor encontrado com a busca e os filtros atuais.
      </Text>
    );
  }

  return (
    <View style={styles.list}>
      {sectors.map((sector) => (
        <SectorCard key={sector.id} onPress={onPress} sector={sector} />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: 16 },
  emptyText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    paddingVertical: 24,
    color: colors.text.subtle,
    textAlign: "center",
  },
});
