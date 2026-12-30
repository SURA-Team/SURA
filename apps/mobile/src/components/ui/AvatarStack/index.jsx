import { StyleSheet, View } from "react-native";
import Avatar from "@/components/ui/Avatar";

/**
 * Avatares sobrepostos, como na lista de propriedades (PROP 11.01): 8px de
 * sobreposição, sem contorno.
 *
 * @param {{ id?: string, name?: string, uri?: string }[]} people quem aparece.
 * @param {number} [max] quantos avatares mostrar.
 */
export default function AvatarStack({
  people = [],
  max = 2,
  size = 24,
  colored = false,
  style,
}) {
  const visible = people.slice(0, max);
  if (visible.length === 0) return null;

  return (
    <View style={[styles.row, style]}>
      {visible.map((person, index) => (
        <Avatar
          colored={colored}
          key={person.id ?? index}
          name={person.name}
          size={size}
          style={index > 0 ? { marginLeft: -8 } : null}
          uri={person.uri}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center" },
});
