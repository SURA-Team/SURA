import { Stack } from "expo-router";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { colors } from "@/theme";

/** Menu Vínculos (FEAT-ORG-008 e TASK-ORG-018). */
export default function LinksLayout() {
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
        <Stack.Screen name="properties/index" />
        <Stack.Screen name="properties/[type]" />
        <Stack.Screen name="sectors/index" />
        <Stack.Screen name="sectors/[id]" />
        <Stack.Screen name="job-titles/index" />
        <Stack.Screen name="job-titles/[id]" />
        <Stack.Screen name="roles/index" />
        <Stack.Screen name="roles/[code]" />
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
