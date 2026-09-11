import {
  Inter_100Thin,
  Inter_100Thin_Italic,
  Inter_200ExtraLight,
  Inter_200ExtraLight_Italic,
  Inter_300Light,
  Inter_300Light_Italic,
  Inter_400Regular,
  Inter_400Regular_Italic,
  Inter_500Medium,
  Inter_500Medium_Italic,
  Inter_600SemiBold,
  Inter_600SemiBold_Italic,
  Inter_700Bold,
  Inter_700Bold_Italic,
  Inter_800ExtraBold,
  Inter_800ExtraBold_Italic,
  Inter_900Black,
  Inter_900Black_Italic,
} from "@expo-google-fonts/inter";
import {
  Montserrat_100Thin,
  Montserrat_100Thin_Italic,
  Montserrat_200ExtraLight,
  Montserrat_200ExtraLight_Italic,
  Montserrat_300Light,
  Montserrat_300Light_Italic,
  Montserrat_400Regular,
  Montserrat_400Regular_Italic,
  Montserrat_500Medium,
  Montserrat_500Medium_Italic,
  Montserrat_600SemiBold,
  Montserrat_600SemiBold_Italic,
  Montserrat_700Bold,
  Montserrat_700Bold_Italic,
  Montserrat_800ExtraBold,
  Montserrat_800ExtraBold_Italic,
  Montserrat_900Black,
  Montserrat_900Black_Italic,
} from "@expo-google-fonts/montserrat";
import { useFonts } from "expo-font";
import { Stack } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import AppOpening from "@/components/ui/AppOpening";
import Loading from "@/components/ui/Loading";
import useAuth from "@/hooks/useAuth";
import AuthProvider from "@/providers/AuthProvider";
import { colors } from "@/theme";

SplashScreen.preventAutoHideAsync();


function AppNavigator() {
  const { isRestoringSession } = useAuth();

  if (isRestoringSession) {
    return (
      <View style={styles.loadingScreen}>
        <Loading accessibilityLabel="Restaurando sessão" />
      </View>
    );
  }

  return (
    <Stack>
      <Stack.Screen name="index" options={{ headerShown: false }} />
      <Stack.Screen
        name="home"
        options={{ animation: "none", headerShown: false }}
      />
      <Stack.Screen
        name="properties"
        options={{ animation: "none", headerShown: false }}
      />
    </Stack>
  );
}

export default function RootLayout() {
  const [fontsLoaded, fontError] = useFonts({
    Inter_100Thin,
    Inter_100Thin_Italic,
    Inter_200ExtraLight,
    Inter_200ExtraLight_Italic,
    Inter_300Light,
    Inter_300Light_Italic,
    Inter_400Regular,
    Inter_400Regular_Italic,
    Inter_500Medium,
    Inter_500Medium_Italic,
    Inter_600SemiBold,
    Inter_600SemiBold_Italic,
    Inter_700Bold,
    Inter_700Bold_Italic,
    Inter_800ExtraBold,
    Inter_800ExtraBold_Italic,
    Inter_900Black,
    Inter_900Black_Italic,
    Montserrat_100Thin,
    Montserrat_100Thin_Italic,
    Montserrat_200ExtraLight,
    Montserrat_200ExtraLight_Italic,
    Montserrat_300Light,
    Montserrat_300Light_Italic,
    Montserrat_400Regular,
    Montserrat_400Regular_Italic,
    Montserrat_500Medium,
    Montserrat_500Medium_Italic,
    Montserrat_600SemiBold,
    Montserrat_600SemiBold_Italic,
    Montserrat_700Bold,
    Montserrat_700Bold_Italic,
    Montserrat_800ExtraBold,
    Montserrat_800ExtraBold_Italic,
    Montserrat_900Black,
    Montserrat_900Black_Italic,
  });

  const [isOpeningVisible, setIsOpeningVisible] = useState(true);
  const [isOpeningReady, setIsOpeningReady] = useState(false);
  // A abertura só começa a tocar depois que o splash nativo sai: enquanto ele
  // estiver na frente, a animação correria escondida e o usuário veria apenas
  // o último pedaço dela.
  const [hasSplashHidden, setHasSplashHidden] = useState(false);

  const areFontsReady = fontsLoaded || Boolean(fontError);

  const handleOpeningReady = useCallback(() => setIsOpeningReady(true), []);

  const handleOpeningFinish = useCallback(() => {
    // Também marca a abertura como pronta: se ela terminar antes do primeiro
    // layout (redução de movimento, por exemplo), o splash nativo ainda sai.
    setIsOpeningReady(true);
    setIsOpeningVisible(false);
  }, []);

  // O splash nativo só sai quando as fontes resolveram e a abertura já está
  // montada e pintada, para não haver um quadro em branco entre as duas.
  useEffect(() => {
    if (!areFontsReady || !isOpeningReady) return;

    SplashScreen.hideAsync()
      .catch(() => {})
      .finally(() => setHasSplashHidden(true));
  }, [areFontsReady, isOpeningReady]);

  return (
    <View style={styles.root}>
      {areFontsReady ? (
        <AuthProvider>
          <AppNavigator />
        </AuthProvider>
      ) : null}

      {isOpeningVisible ? (
        <AppOpening
          isActive={hasSplashHidden}
          onFinish={handleOpeningFinish}
          onReady={handleOpeningReady}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.background.splash,
  },
  loadingScreen: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.background.default,
  },
});
