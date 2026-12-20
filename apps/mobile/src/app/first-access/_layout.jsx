import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";

// Primeiro acesso: troca obrigatória da senha temporária e autocadastro. É a
// única área disponível enquanto as duas etapas não terminam.
export default function FirstAccessLayout() {
  return (
    <>
      <StatusBar style="light" />
      <Stack screenOptions={{ animation: "none", headerShown: false }}>
        <Stack.Screen name="password" />
        <Stack.Screen name="registration" />
      </Stack>
    </>
  );
}
