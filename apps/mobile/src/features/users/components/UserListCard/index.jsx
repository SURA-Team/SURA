import { Children } from "react";
import { StyleSheet, View } from "react-native";
import { colors } from "@/theme";

/** Cartão branco da lista de usuários, com uma divisória entre as linhas (USR 15.01). */
export default function UserListCard({ children, style, ...viewProps }) {
  return (
    <View {...viewProps} style={[styles.card, style]}>
      {Children.map(children, (child, index) => (
        <View style={index > 0 && styles.divided}>{child}</View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  divided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
});
