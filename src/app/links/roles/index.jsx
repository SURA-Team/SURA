import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import PageHeading from "@/components/ui/PageHeading";
import Pagination from "@/components/ui/Pagination";
import StateCard from "@/components/ui/StateCard";
import LinkCard from "@/features/links/components/LinkCard";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import { describeRolePermissions } from "@/features/links/link-messages";
import { findPageOutOfRange } from "@/features/properties/property-list-filters";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { listRoles } from "@/services/job-title-roles/job-title-roles-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors } from "@/theme";

// Seis por página, como as demais listas de Vínculos.
const PAGE_SIZE = 6;

function leave() {
  if (router.canGoBack()) router.back();
  else router.replace("/links");
}

/**
 * Vínculos → Perfis: lista dos perfis, inclusive o `admin` (VINC 06.1 e estados
 * 06.1.1, 06.1.2, 06.1.4 e 06.1.5). Tocar no cartão abre as permissões.
 *
 * PENDENTE na especificação (5.1): `listRoles` não tem busca nem filtro no
 * contrato, por isso a lista não tem "Buscar perfil", "Filtros" nem o estado de
 * nenhum resultado. PENDENTE (Task): o cadastro de perfil não tem tela, por
 * isso "+ Adicionar perfil" não aparece.
 */
export default function LinkRolesScreen() {
  const insets = useSafeAreaInsets();
  const { user } = useAuth();
  const roles = user?.roles;
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useLinkPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.ROLES_READ);
  const [page, setPage] = useState(1);
  const [response, setResponse] = useState(null);
  const [loadState, setLoadState] = useState("loading");

  // Recarrega a cada foco: ao voltar da seleção, a contagem de permissões muda.
  const loadList = useCallback(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    setLoadState("loading");

    listRoles({ page, pageSize: PAGE_SIZE }, { roles })
      .then((nextResponse) => {
        if (!isMounted) return;

        const lastPage = findPageOutOfRange(nextResponse.pagination, page);
        if (lastPage !== null) {
          setPage(lastPage);
          return;
        }

        setResponse(nextResponse);
        setLoadState("ready");
      })
      .catch((error) => {
        if (isMounted) setLoadState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [canRead, page, permissionsLoaded, roles]);

  useFocusEffect(loadList);

  useHardwareBack(
    useCallback(() => {
      leave();
      return true;
    }, []),
  );

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError entity="os perfis" onRetry={permissionsFailed ? reloadPermissions : loadList} />
      );
    }

    if ((permissionsLoaded && !canRead) || loadState === "forbidden") {
      return <LinkNoAccess access="a visualização de perfis" />;
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading entity="perfis" />;

    if (response.pagination.totalItems === 0) {
      return (
        <StateCard
          description="Cadastre o primeiro perfil para começar a organizar os vínculos."
          icon="users"
          title="Nenhum perfil cadastrado ainda"
        />
      );
    }

    return (
      <>
        <View style={styles.list}>
          {response.items.map((role) => (
            <LinkCard
              key={role.code}
              lines={[role.description, describeRolePermissions(role)]}
              onPress={() => router.push(`/links/roles/${encodeURIComponent(role.code)}`)}
              title={role.name}
            />
          ))}
        </View>
        <Pagination {...response.pagination} itemLabel="perfis" onPageChange={setPage} />
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 24 }]}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar"
          onBack={leave}
          subtitle="Escolha um perfil para ver e editar as permissões."
          title="Perfis"
        />
        {renderContent()}
      </ScrollView>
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
  list: { gap: 16 },
});
