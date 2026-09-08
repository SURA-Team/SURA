import { router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useEffect, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppHeader from "../components/AppHeader";
import Button, { BUTTON_SIZES } from "../components/Button";
import Loading from "../components/Loading";
import Pagination from "../components/Pagination";
import PropertiesScreenHeader from "../components/PropertiesScreenHeader";
import PropertyList from "../components/PropertyList";
import useAuth from "../hooks/useAuth";
import { listProperties } from "../services/properties/properties-service";

export default function PropertiesScreen() {
  const { signOut, user } = useAuth();
  const insets = useSafeAreaInsets();
  const [page, setPage] = useState(1);
  const [response, setResponse] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);

    listProperties({ page }).then((nextResponse) => {
      if (!isMounted) return;
      setResponse(nextResponse);
      setIsLoading(false);
    });

    return () => {
      isMounted = false;
    };
  }, [page]);

  async function handleLogout() {
    await signOut();
    router.replace("/");
  }

  return (
    <View style={styles.screen}>
      <StatusBar style="light" />
      <AppHeader onLogout={handleLogout} user={user} />
      <ScrollView
        contentContainerStyle={[
          styles.content,
          { paddingBottom: Math.max(insets.bottom) },
        ]}
        showsVerticalScrollIndicator={false}
      >
        <PropertiesScreenHeader />
        <Button
          iconLeft="plus"
          label="Adicionar Propriedade"
          onPress={() => {}}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.addButton}
        />
        {isLoading || !response ? (
          <View style={styles.loadingContainer}>
            <Loading accessibilityLabel="Carregando propriedades" />
          </View>
        ) : (
          <>
            <PropertyList onEdit={() => {}} properties={response.items} />
            <Pagination {...response.pagination} onPageChange={setPage} />
          </>
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#FDFBF5" },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  addButton: { borderRadius: 12 },
  loadingContainer: {
    minHeight: 260,
    alignItems: "center",
    justifyContent: "center",
  },
});
