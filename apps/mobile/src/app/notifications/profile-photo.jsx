import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import Loading from "@/components/ui/Loading";
import RejectedPhotoNotice from "@/features/first-access/components/RejectedPhotoNotice";
import UnavailableItem from "@/features/notifications/components/UnavailableItem";
import useOpenNotificationItem from "@/features/notifications/useOpenNotificationItem";
import useAuth from "@/hooks/useAuth";
import { NOTIFICATION_MODULES } from "@/services/notifications/notification-types";
import { NOTIFICATION_ROUTES } from "@/services/notifications/notification-routes";
import { getMyProfile } from "@/services/users/users-service";
import { colors } from "@/theme";

function backToCenter() {
  router.replace(NOTIFICATION_ROUTES.CENTER);
}

/**
 * Foto de perfil recusada, aberta pelo aviso (SPEC-040, história 5; D18): o
 * pop-up "Sua foto foi recusada" do USR 17.21, com o envio de outra foto. A
 * foto já trocada, ou a conferência que volta sem ela, mostra o NOTIF 40.10.
 */
export default function RejectedPhotoNotificationScreen() {
  const { fileId } = useLocalSearchParams();
  const { user } = useAuth();
  const [state, setState] = useState({ status: "loading", profile: null });

  useOpenNotificationItem(NOTIFICATION_MODULES.PROFILE, fileId ? [fileId] : []);

  useEffect(() => {
    let active = true;
    getMyProfile({ userId: user?.id, email: user?.email })
      .then((profile) => {
        if (!active) return;
        const isCurrent =
          profile?.photoStatus === "rejected" && (!fileId || profile?.photoFileId === fileId);
        setState({ status: isCurrent ? "ready" : "unavailable", profile });
      })
      .catch(() => {
        if (active) setState({ status: "unavailable", profile: null });
      });
    return () => {
      active = false;
    };
  }, [fileId, user?.email, user?.id]);

  const close = useCallback(() => {
    if (router.canGoBack()) router.back();
    else backToCenter();
  }, []);

  return (
    <View style={styles.screen}>
      {state.status === "loading" ? <Loading size={40} /> : null}
      {state.status === "unavailable" ? (
        <UnavailableItem onBackToCenter={backToCenter} style={styles.card} />
      ) : null}
      <RejectedPhotoNotice
        key={state.profile?.photoFileId ?? "sem-foto"}
        marksSeenOnClose={false}
        onClose={close}
        profile={state.status === "ready" ? state.profile : null}
        visible={state.status === "ready"}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 16,
    backgroundColor: colors.background.default,
  },
  card: { alignSelf: "stretch" },
});
