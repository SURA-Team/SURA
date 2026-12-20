import { StyleSheet, View } from "react-native";
import Avatar from "@/components/ui/Avatar";

/**
 * Avatares sobrepostos, como no rodapé do card de propriedade (PROP 01): 24px,
 * anel branco de 1,5 e 8px de sobreposição.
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
          borderWidth={1.5}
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
