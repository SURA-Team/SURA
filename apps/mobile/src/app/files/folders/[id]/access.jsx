import { router, useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import AccessEditor from "@/features/files/components/AccessEditor";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import {
  createFolderGrant,
  deleteFolderGrant,
  getFolderAccess,
  getFolderGrantOptions,
} from "@/services/files/folders-service";

/**
 * Quem pode acessar a pasta (SPEC-002, US2 e US3; ARQ 02.17 a 02.26 e 02.29 a
 * 02.34). Ao salvar, volta para a pasta com o aviso "Acesso de … salvo." (ARQ 02.26).
 */
export default function FolderAccessScreen() {
  const params = useLocalSearchParams();
  const folderId = String(params.id ?? "");
  const folderName = params.name ? String(params.name) : "Pasta";
  const context = useFileServiceContext();

  const loadAccess = useCallback(() => getFolderAccess(folderId, context), [context, folderId]);
  const loadOptions = useCallback(() => getFolderGrantOptions(folderId, context), [context, folderId]);
  const createGrant = useCallback((input) => createFolderGrant(folderId, input, context), [context, folderId]);
  const deleteGrant = useCallback((grantId) => deleteFolderGrant(folderId, grantId, context), [context, folderId]);

  const goBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace({ pathname: "/files/folders/[id]", params: { id: folderId, name: folderName } });
  }, [folderId, folderName]);

  return (
    <AccessEditor
      breadcrumb={[
        { key: "root", label: "Arquivos", onPress: () => router.replace("/files") },
        { key: folderId, label: folderName },
      ]}
      context={context}
      createGrant={createGrant}
      deleteGrant={deleteGrant}
      loadAccess={loadAccess}
      loadOptions={loadOptions}
      onBack={goBack}
      onSaved={() =>
        router.navigate({
          pathname: "/files/folders/[id]",
          params: { id: folderId, name: folderName, notice: "accessSaved" },
        })
      }
      targetName={folderName}
    />
  );
}
