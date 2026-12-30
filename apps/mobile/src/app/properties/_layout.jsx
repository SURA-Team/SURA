import { Stack } from "expo-router";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { colors } from "@/theme";

export default function PropertiesLayout() {
  const insets = useSafeAreaInsets();

  return (
    // A área segura inferior fica fora da rolagem das telas: assim nada é desenhado sob
    // a barra de navegação translúcida do Android, onde um toque aciona o sistema e não
    // o botão (TASK-ORG-027).
    <View style={[styles.layout, { paddingBottom: insets.bottom }]}>
      <Stack
        screenOptions={{
          contentStyle: styles.screen,
          headerShown: false,
        }}
      >
        <Stack.Screen name="index" options={{ animation: "none" }} />
        <Stack.Screen name="[id]/index" />
        <Stack.Screen name="[id]/edit" />
        <Stack.Screen name="[id]/collaborators" />
        <Stack.Screen name="[id]/history" />
        <Stack.Screen name="[id]/sectors/[sectorId]/index" />
        <Stack.Screen name="[id]/sectors/[sectorId]/edit" />
        <Stack.Screen name="[id]/sectors/[sectorId]/collaborators" />
        <Stack.Screen name="[id]/sectors/[sectorId]/history" />
        <Stack.Screen name="new" />
      </Stack>
    </View>
  );
}

const styles = StyleSheet.create({
  layout: {
    flex: 1,
    backgroundColor: colors.background.default,
  },
  screen: {
    backgroundColor: colors.background.default,
  },
});
