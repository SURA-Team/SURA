import { router, useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import { ScrollView, StyleSheet } from "react-native";
import BackButton from "@/components/ui/BackButton";
import { RejectedFileResult } from "@/features/files/components/FileUploadResult";
import useOpenNotificationItem from "@/features/notifications/useOpenNotificationItem";
import useHardwareBack from "@/hooks/useHardwareBack";
import { NOTIFICATION_MODULES } from "@/services/notifications/notification-types";
import { colors } from "@/theme";

function goBack() {
  if (router.canGoBack()) router.back();
  else router.replace("/files");
}

/**
 * Arquivo recusado, aberto pelo aviso (SPEC-040, cenário 4.2; D12): o estado
 * ARQ 01.21, sem consultar o arquivo, que já foi removido, e sem o motivo.
 */
export default function RejectedFileScreen() {
  const { fileId } = useLocalSearchParams();
  const id = Array.isArray(fileId) ? fileId[0] : fileId;
  useOpenNotificationItem(NOTIFICATION_MODULES.FILES, id ? [id] : []);

  useHardwareBack(
    useCallback(() => {
      goBack();
      return true;
    }, []),
  );

  return (
    <ScrollView contentContainerStyle={styles.content} style={styles.screen}>
      <BackButton onPress={goBack} variant="frame" />
      <RejectedFileResult
        onSendAnother={() => router.replace("/files/upload")}
        onViewFiles={() => router.replace("/files")}
      />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 24,
    gap: 16,
  },
});
