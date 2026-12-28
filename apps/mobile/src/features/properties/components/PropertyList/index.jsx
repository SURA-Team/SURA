import { StyleSheet, View } from "react-native";
import PropertyCard from "@/features/properties/components/PropertyCard";
import { colors } from "@/theme";

/** A lista num cartão só, com um divisor entre as propriedades (PROP 11.01). */
export default function PropertyList({ properties, onPress }) {
  return (
    <View style={styles.list}>
      {properties.map((property, index) => (
        <View key={property.id} style={index > 0 && styles.divider}>
          <PropertyCard onPress={onPress} property={property} />
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  divider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
});
