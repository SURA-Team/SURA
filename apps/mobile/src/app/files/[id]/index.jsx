import { Image } from "expo-image";
import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import StatusBadge from "@/components/ui/StatusBadge";
import FileInfoCard from "@/features/files/components/FileInfoCard";
import FileStateMessage from "@/features/files/components/FileStateMessage";
import PdfPreview from "@/features/files/components/PdfPreview";
import {
  PREVIEW_STATE,
  msUntilAccessExpires,
  previewKindFor,
  previewStateForError,
  previewStateForFile,
} from "@/features/files/file-preview-model";
import {
  CONTENT_TYPE_BADGE,
  formatFileDate,
  formatFileSize,
  getContentTypeLabel,
  getFileDisplayName,
} from "@/features/files/file-presentation";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import useOpenNotificationItem from "@/features/notifications/useOpenNotificationItem";
import useHardwareBack from "@/hooks/useHardwareBack";
import { getFile, getFilePreviewUrl } from "@/services/files/files-service";
import { NOTIFICATION_MODULES } from "@/services/notifications/notification-types";
import { colors, fontVariants } from "@/theme";

const BACK_TO_FILES = "Voltar para arquivos";

// Estados sem os dados do arquivo: só o título "Arquivo" e o cartão (ARQ 01.28 a
// 01.31). O acesso expirado não oferece "Solicitar novo acesso" (FR-017).
const FULL_SCREEN_STATES = Object.freeze({
  [PREVIEW_STATE.FORBIDDEN]: {
    iconName: "lock-key",
    tone: "strong",
    title: "Você não tem acesso a esta área",
    description: "Peça acesso a um administrador.",
  },
  [PREVIEW_STATE.EXPIRED]: {
    iconName: "clock-outline",
    title: "O acesso a este arquivo venceu",
    description: "Volte para a lista e abra o arquivo de novo.",
  },
  [PREVIEW_STATE.UNAVAILABLE]: {
    iconName: "archive",
    title: "Arquivo indisponível",
    description: "Este arquivo foi removido ou não está mais disponível.",
  },
  [PREVIEW_STATE.ERROR]: {
    iconName: "alert-triangle",
    tone: "warning",
    title: "Não foi possível carregar o arquivo",
    description: "Confira sua internet e tente novamente.",
  },
});

/**
 * Pré-visualização e detalhe do arquivo (SPEC-001, História 4; ARQ 01.23 a
 * 01.31). Nenhum estado oferece baixar (FR-019).
 */
export default function FilePreviewScreen() {
  const params = useLocalSearchParams();
  const { id } = params;
  const fileId = Array.isArray(id) ? id[0] : id;
  const context = useFileServiceContext();
  // O aviso do arquivo liberado fica lido com o arquivo aberto (SPEC-040, D11).
  useOpenNotificationItem(NOTIFICATION_MODULES.FILES, fileId ? [fileId] : []);
  const [file, setFile] = useState(null);
  const [state, setState] = useState(PREVIEW_STATE.LOADING);
  // O acesso de leitura vive só em memória e sai ao expirar (ADR-015).
  const [readAccess, setReadAccess] = useState(null);
  const [loadCount, setLoadCount] = useState(0);

  const leavePreview = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/files");
  }, []);

  useHardwareBack(
    useCallback(() => {
      leavePreview();
      return true;
    }, [leavePreview]),
  );

  useEffect(() => {
    let isMounted = true;

    async function load() {
      try {
        const nextFile = await getFile(fileId, context);
        if (!isMounted) return;
        setFile(nextFile);

        const fileState = previewStateForFile(nextFile);
        if (fileState) {
          setState(fileState);
          return;
        }

        const access = await getFilePreviewUrl(fileId, context);
        if (!isMounted) return;
        setReadAccess({
          url: access.url,
          expiresInMs: msUntilAccessExpires(access.expiresAt),
        });
        setState(PREVIEW_STATE.READY);
      } catch (error) {
        if (isMounted) setState(previewStateForError(error));
      }
    }

    load();

    return () => {
      isMounted = false;
    };
  }, [context, fileId, loadCount]);

  // O conteúdo deixa de ser exibido quando o acesso expira (FR-016).
  useEffect(() => {
    if (!readAccess) return undefined;

    const timeoutId = setTimeout(() => {
      setReadAccess(null);
      setState(PREVIEW_STATE.EXPIRED);
    }, readAccess.expiresInMs);

    return () => clearTimeout(timeoutId);
  }, [readAccess]);

  // "Tentar novamente" refaz a consulta inteira.
  function retry() {
    setReadAccess(null);
    setState(PREVIEW_STATE.LOADING);
    setLoadCount((count) => count + 1);
  }

  // Sem o acesso, o temporizador de expiração não troca o erro por "acesso
  // expirado".
  const handleContentError = useCallback(() => {
    setReadAccess(null);
    setState(PREVIEW_STATE.ERROR);
  }, []);

  function renderContent() {
    if (state === PREVIEW_STATE.LOADING) {
      return (
        <View
          accessibilityLabel="Carregando arquivo…"
          accessibilityLiveRegion="polite"
          accessibilityRole="progressbar"
          accessibilityState={{ busy: true }}
          style={styles.skeleton}
        >
          <View style={styles.skeletonTitle} />
          <View style={styles.skeletonMeta} />
          <View style={styles.skeletonArea}>
            <Loading accessible={false} size={28} variant="spinner" />
            <Text style={styles.loadingText}>Carregando arquivo…</Text>
          </View>
        </View>
      );
    }

    const fullScreen = FULL_SCREEN_STATES[state];
    if (fullScreen) {
      return (
        <>
          <Text accessibilityRole="header" style={styles.title}>Arquivo</Text>
          <FileStateMessage
            {...fullScreen}
            action={
              state === PREVIEW_STATE.ERROR
                ? { label: "Tentar novamente", onPress: retry }
                : { label: BACK_TO_FILES, onPress: leavePreview }
            }
          />
        </>
      );
    }

    const name = getFileDisplayName(file);
    const typeLabel = getContentTypeLabel(file.contentType);
    const uploadDate = formatFileDate(file.uploadedAt);

    return (
      <>
        <Text accessibilityRole="header" style={styles.title}>{name}</Text>
        <View style={styles.metaRow}>
          <StatusBadge
            accessibilityLabel={`Tipo: ${typeLabel}`}
            background={CONTENT_TYPE_BADGE.background}
            color={CONTENT_TYPE_BADGE.color}
            label={typeLabel}
          />
          <Text style={styles.metaText}>Enviado em {uploadDate}</Text>
        </View>

        {renderPreview(name)}

        <FileInfoCard
          rows={[
            { label: "Tipo", value: typeLabel },
            // `sizeBytes` é opcional no contrato: sem ele, a linha não aparece (ARQ 01.23).
            ...(typeof file.sizeBytes === "number"
              ? [{ label: "Tamanho", value: formatFileSize(file.sizeBytes) }]
              : []),
            { label: "Enviado em", value: uploadDate },
            // O nome pode não vir, quando o Serviço de Usuários não responde (FR-020).
            ...(file.uploadedByName ? [{ label: "Enviado por", value: file.uploadedByName }] : []),
          ]}
          title="Informações"
        />

        {/* Arquivo numa pasta: quem pode acessar, seguindo a pasta ou com acesso
            próprio (SPEC-002, ARQ 02.27 e 02.28). O ponto de entrada não tem frame. */}
        {file.folderId ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Quem pode acessar"
            onPress={() =>
              router.push({
                pathname: "/files/folders/[id]/files/[fileId]/access",
                params: {
                  id: file.folderId,
                  fileId: file.id,
                  fileName: getFileDisplayName(file),
                  ...(params.folderName ? { folderName: String(params.folderName) } : {}),
                },
              })
            }
            size={BUTTON_SIZES.LARGE}
            style={styles.accessButton}
          />
        ) : null}
      </>
    );
  }

  function renderPreview(name) {
    if (state === PREVIEW_STATE.QUARANTINED) {
      return (
        <FileStateMessage
          description="A prévia aparece quando o arquivo for liberado."
          iconName="clock-outline"
          title="Arquivo em verificação"
          tone="warning"
        />
      );
    }
    if (state !== PREVIEW_STATE.READY || !readAccess) {
      return (
        <FileStateMessage
          description="Não dá para mostrar este tipo de arquivo aqui. Veja os dados dele abaixo."
          iconName="eye"
          title="Prévia indisponível"
        />
      );
    }

    const label = `Pré-visualização de ${name}`;
    if (previewKindFor(file.contentType) === "pdf") {
      return (
        <PdfPreview
          key={readAccess.url}
          label={label}
          onError={handleContentError}
          url={readAccess.url}
        />
      );
    }
    return (
      <Image
        accessibilityLabel={label}
        cachePolicy="none"
        contentFit="contain"
        onError={handleContentError}
        source={{ uri: readAccess.url }}
        style={styles.previewImage}
      />
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <BackButton
          accessibilityLabel={BACK_TO_FILES}
          onPress={leavePreview}
          style={styles.back}
          variant="frame"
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
    paddingTop: 11,
    paddingBottom: 24,
    gap: 16,
  },
  // O título fica logo abaixo de "Voltar", a 4 px (ARQ 01.23).
  back: { marginBottom: -12 },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
  },
  accessButton: { borderRadius: 12 },
  metaRow: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 },
  metaText: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  previewImage: {
    width: "100%",
    height: 300,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  // Esqueleto do título, da linha de tipo e data e da área (ARQ 01.26).
  skeleton: { paddingTop: 8 },
  skeletonTitle: {
    width: 220,
    height: 20,
    borderRadius: 6,
    backgroundColor: colors.palette.grey[200],
  },
  skeletonMeta: {
    width: 140,
    height: 12,
    marginTop: 8,
    marginBottom: 16,
    borderRadius: 6,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  skeletonArea: {
    height: 300,
    gap: 12,
    borderRadius: 12,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  loadingText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
});
