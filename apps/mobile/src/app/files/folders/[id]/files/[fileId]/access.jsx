import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import { BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import AccessEditor from "@/features/files/components/AccessEditor";
import FileAccessToggle from "@/features/files/components/FileAccessToggle";
import FileUploadAlert, { UPLOAD_ALERT_TONES } from "@/features/files/components/FileUploadAlert";
import { ownerShortName } from "@/features/files/folder-access-model";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import {
  createFileGrant,
  deleteFileGrant,
  getFileAccess,
  getFolderAccess,
  getFolder,
  getFolderGrantOptions,
  setFileAccessMode,
} from "@/services/files/folders-service";
import { colors, fontVariants } from "@/theme";

/**
 * Quem pode acessar o arquivo (SPEC-002, US2-c7; ARQ 02.27 e 02.28; FR-014).
 * Seguindo a pasta, a tela mostra as concessões da pasta, só leitura. Ao passar a
 * ter acesso próprio, o servidor copia as concessões vigentes da pasta (M2), e a
 * lista passa a ser do arquivo; voltar a seguir a pasta retira as do arquivo (M4).
 */
export default function FileAccessScreen() {
  const params = useLocalSearchParams();
  const folderId = String(params.id ?? "");
  const fileId = String(params.fileId ?? "");
  const [folderName, setFolderName] = useState(params.folderName ? String(params.folderName) : "Pasta");
  const fileName = params.fileName ? String(params.fileName) : "Arquivo";
  const context = useFileServiceContext();
  const [switching, setSwitching] = useState(false);
  const hasFolderName = Boolean(params.folderName);

  // Aberta pelo detalhe do arquivo sem o nome da pasta: busca o nome para os
  // textos da tela. Sem ele, a tela fica com "Pasta".
  useEffect(() => {
    if (hasFolderName) return undefined;
    let isCurrent = true;
    getFolder(folderId, context)
      .then((folder) => isCurrent && setFolderName(folder.name))
      .catch(() => {});
    return () => {
      isCurrent = false;
    };
  }, [context, folderId, hasFolderName]);
  const [confirmFollow, setConfirmFollow] = useState(null);
  const [switchFailed, setSwitchFailed] = useState(false);

  // No modo "folder", a lista é a da pasta; no "own", a do arquivo.
  const loadAccess = useCallback(async () => {
    const fileAccess = await getFileAccess(folderId, fileId, context);
    // `FileAccess` não traz a unidade dona: ela vem da pasta, para os textos.
    if (fileAccess.mode === "own") {
      const folder = await getFolder(folderId, context);
      return { ...fileAccess, ownerUnit: folder.ownerUnit };
    }
    const folderAccess = await getFolderAccess(folderId, context);
    return { ...fileAccess, ownerUnit: folderAccess.ownerUnit, grants: folderAccess.grants };
  }, [context, fileId, folderId]);
  const loadOptions = useCallback(() => getFolderGrantOptions(folderId, context), [context, folderId]);
  const createGrant = useCallback(
    (input) => createFileGrant(folderId, fileId, input, context),
    [context, fileId, folderId],
  );
  const deleteGrant = useCallback(
    (grantId) => deleteFileGrant(folderId, fileId, grantId, context),
    [context, fileId, folderId],
  );

  const goBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/files/${encodeURIComponent(fileId)}`);
  }, [fileId]);

  async function changeMode(mode, reload) {
    setSwitching(true);
    setSwitchFailed(false);
    try {
      await setFileAccessMode(folderId, fileId, { mode }, context);
      reload();
    } catch {
      setSwitchFailed(true);
    } finally {
      setSwitching(false);
    }
  }

  return (
    <View style={styles.screen}>
      <AccessEditor
        breadcrumb={[
          {
            key: folderId,
            label: folderName,
            onPress: () => router.navigate({ pathname: "/files/folders/[id]", params: { id: folderId, name: folderName } }),
          },
          { key: fileId, label: fileName },
        ]}
        context={context}
        createGrant={createGrant}
        deleteGrant={deleteGrant}
        isEditable={(access) => access.mode === "own"}
        loadAccess={loadAccess}
        loadOptions={loadOptions}
        onBack={goBack}
        onSaved={goBack}
        showOwnerNotice={false}
        renderTop={(access, reload) => (
          <>
            <FileAccessToggle
              disabled={!access.canManageAccess || switching}
              folderName={folderName}
              followsFolder={access.mode !== "own"}
              onChange={(follows) => {
                if (follows) setConfirmFollow(() => () => changeMode("folder", reload));
                else changeMode("own", reload);
              }}
            />
            {switchFailed ? (
              <InlineAlert
                description="Não foi possível trocar o acesso do arquivo. Tente novamente."
                tone={ALERT_TONES.DANGER}
              />
            ) : null}
            {access.mode === "own" ? (
              <FileUploadAlert
                description={`Este arquivo passa a ter acesso próprio. Mudanças na pasta não valem mais para ele. Os responsáveis do ${ownerShortName(access.ownerUnit)} e a Diretoria continuam com acesso.`}
                descriptionStyle={styles.ownNoticeText}
                tone={UPLOAD_ALERT_TONES.WARNING}
              />
            ) : null}
          </>
        )}
        targetName={fileName}
      />
      <AppModal
        description={`O arquivo volta a ter o acesso da pasta ${folderName}, e as concessões próprias dele são retiradas.`}
        iconBackground={colors.wireframe.stateWarningSurface}
        iconColor={colors.wireframe.stateWarningIcon}
        iconName="alert-triangle"
        iconSize={32}
        onRequestClose={() => setConfirmFollow(null)}
        primaryAction={{
          label: "Usar o acesso da pasta",
          buttonStyle: BUTTON_STYLES.DANGER,
          onPress: () => {
            const run = confirmFollow;
            setConfirmFollow(null);
            run?.();
          },
        }}
        secondaryAction={{ label: "Manter acesso próprio", onPress: () => setConfirmFollow(null) }}
        title="Voltar a usar o acesso da pasta?"
        variant="frame"
        visible={Boolean(confirmFollow)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  // ARQ 02.28: o aviso do acesso próprio tem a letra média.
  ownNoticeText: fontVariants.inter.medium,
});
