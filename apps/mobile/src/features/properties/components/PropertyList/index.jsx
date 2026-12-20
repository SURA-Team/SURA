import { StyleSheet, View } from "react-native";
import PropertyCard from "@/features/properties/components/PropertyCard";

export default function PropertyList({ properties, onPress }) {
  return (
    <View style={styles.list}>
      {properties.map((property) => (
        <PropertyCard
          key={property.id}
          onPress={onPress}
          property={property}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: 16 },
});
