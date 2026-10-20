import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import BackButton from "@/components/ui/BackButton";
import { BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SkeletonList from "@/components/ui/SkeletonList";
import UserDetails from "@/features/users/components/UserDetails";
import { canInactivateUser } from "@/features/users/user-inactivation";
import useServiceContext from "@/features/users/useServiceContext";
import useHardwareBack from "@/hooks/useHardwareBack";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getUser } from "@/services/users/users-service";
import { colors } from "@/theme";

const LOAD_STATE = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
  // `USER_NOT_FOUND` e `FORBIDDEN` (fora do escopo) não se distinguem na tela
  // (ADR-007 e ADR-019).
  UNAVAILABLE: "unavailable",
});

export default function UserDetailsScreen() {
  const { id } = useLocalSearchParams();
  const userId = Array.isArray(id) ? id[0] : id;
  const insets = useSafeAreaInsets();
  const context = useServiceContext();
  const { permissions, isLoading: isLoadingPermissions } = usePermissionsState();
  const canInactivate = permissions.includes(PERMISSIONS.USERS_INACTIVATE);
  const [user, setUser] = useState(null);
  const [loadState, setLoadState] = useState(LOAD_STATE.LOADING);

  const leaveDetails = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/users");
  }, []);

  useHardwareBack(
    useCallback(() => {
      leaveDetails();
      return true;
    }, [leaveDetails]),
  );

  const load = useCallback(() => {
    let isMounted = true;
    setLoadState(LOAD_STATE.LOADING);

    getUser(userId, context)
      .then((nextUser) => {
        if (!isMounted) return;
        setUser(nextUser);
        setLoadState(LOAD_STATE.READY);
      })
      .catch((error) => {
        if (!isMounted) return;
        const isUnavailable = ["USER_NOT_FOUND", "FORBIDDEN"].includes(error?.code);
        setLoadState(isUnavailable ? LOAD_STATE.UNAVAILABLE : LOAD_STATE.ERROR);
      });

    return () => {
      isMounted = false;
    };
  }, [context, userId]);

  // A cada foco: ao voltar da inativação, a tela mostra o usuário inativo.
  useFocusEffect(load);

  function renderContent() {
    if (loadState === LOAD_STATE.LOADING || isLoadingPermissions) {
      return <SkeletonList count={2} label="Carregando usuário…" lines={4} />;
    }

    if (loadState === LOAD_STATE.ERROR) {
      return (
        <EmptyState
          action={{
            buttonStyle: BUTTON_STYLES.OUTLINE,
            label: "Tentar novamente",
            onPress: load,
          }}
          alert
          description="Verifique sua conexão e tente novamente."
          iconName="offline"
          title="Não foi possível carregar o usuário"
        />
      );
    }

    if (loadState === LOAD_STATE.UNAVAILABLE || !user) {
      return (
        <EmptyState
          action={{
            buttonStyle: BUTTON_STYLES.OUTLINE,
            label: "Voltar para usuários",
            onPress: leaveDetails,
          }}
          alert
          description="Ele pode ter sido removido ou estar fora do seu escopo de acesso."
          iconName="search"
          title="Usuário não encontrado ou sem acesso"
        />
      );
    }

    return (
      <UserDetails
        canInactivate={canInactivateUser(user, canInactivate)}
        onInactivate={() => router.push(`/users/${user.id}/inactivate`)}
        user={user}
      />
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[
          styles.content,
          { paddingBottom: Math.max(24, insets.bottom + 24) },
        ]}
        showsVerticalScrollIndicator={false}
      >
        <BackButton accessibilityLabel="Voltar para usuários" onPress={leaveDetails} />
        <ScreenHeader subtitle="Dados cadastrais do usuário." title="Detalhes do usuário" />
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
});
