import { router } from "expo-router";
import { useCallback } from "react";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import FileUploadFlow from "@/features/files/components/FileUploadFlow";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import { colors } from "@/theme";

/** Envio de arquivo a partir da lista (FEAT-ARQ-001, frames ARQ 02). */
export default function UploadFileScreen() {
  const insets = useSafeAreaInsets();
  const context = useFileServiceContext();

  const leaveUpload = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/files");
  }, []);

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={Math.max(insets.bottom, 24)}
        showsVerticalScrollIndicator={false}
      >
        <FileUploadFlow context={context} onExit={leaveUpload} onViewFiles={leaveUpload} />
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
  },
});
