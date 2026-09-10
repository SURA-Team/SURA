import { StyleSheet, View } from "react-native";
import PropertyCard from "@/features/properties/components/PropertyCard";
import { spacing } from "@/theme";

export default function PropertyList({ properties, onEdit }) {
  return (
    <View style={styles.list}>
      {properties.map((property) => (
        <PropertyCard key={property.id} onEdit={onEdit} property={property} />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: spacing.lg },
});
