import { router, useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import { StyleSheet, View } from "react-native";
import FileUploadFlow from "@/features/files/components/FileUploadFlow";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import { colors } from "@/theme";

/**
 * Envio de arquivos a partir da lista (SPEC-001, ARQ 01.01 a 01.22 e 01.34).
 * O fluxo tem a própria rolagem, com a barra de ação fixa abaixo dela.
 */
export default function UploadFileScreen() {
  const context = useFileServiceContext();
  // Envio iniciado dentro de uma pasta (SPEC-002, FR-021).
  const { folderId, folderName } = useLocalSearchParams();
  const folder = folderId ? { id: String(folderId), name: String(folderName ?? "") } : null;

  const leaveUpload = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/files");
  }, []);

  // "Ver arquivo" do ARQ 01.20 abre a pré-visualização no lugar do envio.
  const viewFile = useCallback((fileId) => {
    router.replace(`/files/${encodeURIComponent(fileId)}`);
  }, []);

  return (
    <View style={styles.screen}>
      <FileUploadFlow
        context={context}
        folder={folder}
        onExit={leaveUpload}
        onViewFile={viewFile}
        onViewFiles={leaveUpload}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
});
