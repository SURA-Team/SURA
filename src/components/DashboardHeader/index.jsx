import { Pressable, StyleSheet, Text, useWindowDimensions, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Icon from "../Icon";
import Logo from "../Logo";

export default function DashboardHeader({ onMenu }) {
  const { width } = useWindowDimensions();
  const compact = width < 360;

  return (
    <SafeAreaView edges={["top", "left", "right"]} style={styles.header}>
      <View style={[styles.content, compact && styles.compactContent]}>
        <View style={[styles.brand, compact && styles.compactBrand]}>
          <View style={[styles.logo, compact && styles.compactLogo]}><Logo width={28} height={34} color="#8E72FF" /></View>
          <View>
            <Text style={[styles.name, compact && styles.compactName]}>S.U.R.A.</Text>
            <Text style={[styles.subtitle, compact && styles.compactSubtitle]}>Rede Andrade</Text>
          </View>
        </View>
        <View style={[styles.actions, compact && styles.compactActions]}>
          <View accessible accessibilityRole="image" accessibilityLabel="Busca" style={styles.action}>
            <Icon name="search" size={20} color="#FFFFFF" />
          </View>
          <View accessible accessibilityRole="image" accessibilityLabel="Notificações" style={styles.action}>
            <Icon name="bell" size={20} color="#FFFFFF" />
            <View style={styles.badge} />
          </View>
          <Pressable accessibilityRole="button" accessibilityLabel="Abrir menu" onPress={onMenu}
            style={({ pressed }) => [styles.action, pressed && styles.pressed]}>
            <Icon name="menu" size={20} color="#FFFFFF" />
          </Pressable>
        </View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  header: { backgroundColor: "#1B1263", borderBottomLeftRadius: 14, borderBottomRightRadius: 14,
    boxShadow: "0px 5px 14px rgba(27, 18, 99, 0.12)" },
  content: { width: "100%", maxWidth: 720, alignSelf: "center", paddingHorizontal: 26,
    paddingTop: 28, paddingBottom: 30, flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12 },
  brand: { flexDirection: "row", alignItems: "center", gap: 14, flexShrink: 1 },
  logo: { width: 46, height: 46, borderRadius: 14, backgroundColor: "#FFFFFF", alignItems: "center", justifyContent: "center" },
  name: { fontFamily: "Montserrat_700Bold", fontSize: 20, color: "#FFFFFF" },
  subtitle: { fontFamily: "Montserrat_400Regular", fontSize: 11, color: "#C1BBDD" },
  actions: { flexDirection: "row", gap: 10 },
  action: { width: 44, height: 44, borderRadius: 22, backgroundColor: "#322978", alignItems: "center", justifyContent: "center" },
  pressed: { opacity: 0.65 },
  compactContent: { paddingHorizontal: 14, gap: 8 },
  compactBrand: { gap: 8 },
  compactLogo: { width: 40, height: 40 },
  compactName: { fontSize: 18 },
  compactSubtitle: { fontSize: 10 },
  compactActions: { gap: 4 },
  badge: { position: "absolute", top: 10, right: 11, width: 6, height: 6, borderRadius: 3, backgroundColor: "#FF705D", borderWidth: 1, borderColor: "#322978" },
});
