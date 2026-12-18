import { StyleSheet, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors } from "@/theme";

/** Miniatura do evento na linha do tempo: 40 por 40, lilás (HIST 12.08). */
export default function HistoryEventIcon({ name }) {
  return (
    <View importantForAccessibility="no-hide-descendants" style={styles.box}>
      <Icon color={colors.brand.primary} name={name} size={20} />
    </View>
  );
}

const styles = StyleSheet.create({
  box: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
});
