import { router, useFocusEffect } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useCallback, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppHeader from "@/components/layout/AppHeader";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import Pagination from "@/components/ui/Pagination";
import ScreenHeader from "@/components/ui/ScreenHeader";
import PropertyFilterSection from "@/features/properties/components/PropertyFilterSection";
import PropertyList from "@/features/properties/components/PropertyList";
import PropertySearchSection from "@/features/properties/components/PropertySearchSection";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import useUserPermissions from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { listProperties } from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

const FILTER_FIELDS = [
  {
    key: "type",
    label: "Tipo de propriedade",
    placeholder: "Todos os tipos",
    options: [
      { label: "Todos os tipos", value: "" },
      { label: "Hotel", value: "hotel" },
      { label: "Sede administrativa", value: "headquarters" },
    ],
  },
  {
    key: "region",
    label: "Região",
    placeholder: "Todas as regiões",
    options: [
      { label: "Todas as regiões", value: "" },
      { label: "Norte", value: "north" },
      { label: "Nordeste", value: "northeast" },
      { label: "Centro-Oeste", value: "midwest" },
      { label: "Sudeste", value: "southeast" },
      { label: "Sul", value: "south" },
    ],
  },
];

export default function PropertiesScreen() {
  const { signOut, user } = useAuth();
  const permissions = useUserPermissions();
  const insets = useSafeAreaInsets();
  const canCreateProperty = permissions.includes(PERMISSIONS.PROPERTIES_CREATE);
  const [page, setPage] = useState(1);
  const [response, setResponse] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const [search, setSearch] = useState("");
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState({ type: "", region: "" });
  const [appliedFilters, setAppliedFilters] = useState({ type: "", region: "" });

  // Recarrega a cada foco, e não só na montagem: ao voltar do cadastro a lista
  // precisa mostrar a propriedade recém-criada.
  useFocusEffect(
    useCallback(() => {
      let isMounted = true;
      setIsLoading(true);
      setLoadError(false);

      listProperties({ page, search, filters: appliedFilters })
        .then((nextResponse) => {
          if (isMounted) setResponse(nextResponse);
        })
        .catch(() => {
          if (isMounted) setLoadError(true);
        })
        .finally(() => {
          if (isMounted) setIsLoading(false);
        });

      return () => {
        isMounted = false;
      };
    }, [appliedFilters, page, search]),
  );

  function handleSearchChange(value) {
    setSearch(value);
    setPage(1);
  }

  function handleFilterChange(key, value) {
    setDraftFilters((current) => ({ ...current, [key]: value }));
  }

  function handleClearFilters() {
    const clearedFilters = { type: "", region: "" };
    setDraftFilters(clearedFilters);
    setAppliedFilters(clearedFilters);
    setPage(1);
  }

  function handleApplyFilters() {
    setAppliedFilters({ ...draftFilters });
    setPage(1);
  }

  async function handleLogout() {
    await signOut();
    router.replace("/");
  }

  // O menu navega com `replace`, então normalmente não há pilha para desempilhar:
  // o voltar do Android cai na tela inicial em vez de minimizar o app.
  const handleHardwareBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/home");
    return true;
  }, []);

  useHardwareBack(handleHardwareBack);

  return (
    <View style={styles.screen}>
      <StatusBar style="light" />
      {/* A tela já carregou as permissões; repassá-las evita que o cabeçalho
          faça a mesma consulta de novo. */}
      <AppHeader onLogout={handleLogout} permissions={permissions} user={user} />
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={insets.bottom}
        showsVerticalScrollIndicator={false}
      >
        <ScreenHeader
          subtitle="Gerencie todas as propriedades cadastradas."
          title="Propriedades"
        />
        {/* Cadastrar é privilégio de quem tem `properties.create`; um perfil
            comum ou de gerente só enxerga a listagem. */}
        {canCreateProperty && (
          <Button
            iconLeft="plus"
            label="Adicionar Propriedade"
            onPress={() => router.push("/properties/new")}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.addButton}
          />
        )}
        <PropertySearchSection
          filtersVisible={filtersVisible}
          onChangeText={handleSearchChange}
          onFilterPress={() => setFiltersVisible((visible) => !visible)}
          value={search}
        />
        {filtersVisible && (
          <PropertyFilterSection
            fields={FILTER_FIELDS}
            onApply={handleApplyFilters}
            onChange={handleFilterChange}
            onClear={handleClearFilters}
            values={draftFilters}
          />
        )}
        {isLoading ? (
          <View style={styles.loadingContainer}>
            <Loading accessibilityLabel="Carregando propriedades" />
          </View>
        ) : loadError || !response ? (
          <View style={styles.loadingContainer}>
            <Text style={styles.errorText}>
              Não foi possível carregar as propriedades. Tente novamente em
              alguns instantes.
            </Text>
          </View>
        ) : (
          <>
            <PropertyList
              onEdit={() => {}}
              onPress={(property) => router.push(`/properties/${property.id}`)}
              properties={response.items}
            />
            <Pagination
              {...response.pagination}
              itemLabel="propriedades"
              onPageChange={setPage}
            />
          </>
        )}
      </KeyboardAwareScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  // O `gap: 16` do container já separa o botão da busca; a margem soma a ele
  // para chegar aos mesmos 24 do respiro no fim da lista e do topo do conteúdo.
  addButton: { borderRadius: 12, marginBottom: 8 },
  loadingContainer: {
    minHeight: 260,
    alignItems: "center",
    justifyContent: "center",
  },
  errorText: {
    ...typography.body,
    ...fontVariants.montserrat.regular,
    color: colors.status.dangerText,
    textAlign: "center",
  },
});
