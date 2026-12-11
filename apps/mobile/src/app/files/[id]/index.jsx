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
import {
  PREVIEW_STATE,
  msUntilAccessExpires,
  previewStateForError,
  previewStateForFile,
} from "@/features/files/file-preview-model";
import {
  CONTENT_TYPE_BADGE,
  QUARANTINED_BADGE,
  findUploaderName,
  formatFileDate,
  getContentTypeLabel,
  getFileDisplayName,
} from "@/features/files/file-presentation";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import useFileUploaderOptions from "@/features/files/useFileUploaderOptions";
import useHardwareBack from "@/hooks/useHardwareBack";
import {
  FILE_STATUS,
  getFile,
  getFilePreviewUrl,
} from "@/services/files/files-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

// Estados que ocupam a tela inteira, sem o cabeçalho do arquivo (ARQ 03.4 a
// 03.7). Os demais mantêm o nome, o tipo e o bloco "Informações".
const FULL_SCREEN_STATES = Object.freeze({
  [PREVIEW_STATE.FORBIDDEN]: {
    iconName: "lock",
    title: "Você não tem acesso a este arquivo",
    description: "Fale com um administrador para liberar a visualização.",
    actionLabel: "Voltar para arquivos",
  },
  [PREVIEW_STATE.EXPIRED]: {
    iconName: "lock",
    title: "O acesso a este arquivo expirou",
    description: "Solicite um novo acesso para ver o arquivo.",
    actionLabel: "Solicitar novo acesso",
  },
  [PREVIEW_STATE.UNAVAILABLE]: {
    iconName: "lock",
    title: "Arquivo indisponível",
    description: "Este arquivo foi removido ou não está mais disponível.",
    actionLabel: "Voltar para arquivos",
  },
  [PREVIEW_STATE.ERROR]: {
    iconName: "alert-circle",
    tone: "warning",
    title: "Não foi possível carregar o arquivo",
    description: "Verifique sua conexão e tente novamente.",
    actionLabel: "Tentar novamente",
  },
});

/** Pré-visualização e detalhe do arquivo (FEAT-ARQ-002, frames ARQ 03). */
export default function FilePreviewScreen() {
  const params = useLocalSearchParams();
  const { id } = params;
  const fileId = Array.isArray(id) ? id[0] : id;
  const context = useFileServiceContext();
  const [file, setFile] = useState(null);
  const [state, setState] = useState(PREVIEW_STATE.LOADING);
  // O acesso de leitura vive só em memória e sai ao expirar (ADR-015).
  const [readAccess, setReadAccess] = useState(null);
  const [loadCount, setLoadCount] = useState(0);
  const uploaderOptions = useFileUploaderOptions(context);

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

  // O conteúdo deixa de ser exibido quando o acesso expira (FEAT-ARQ-002).
  useEffect(() => {
    if (!readAccess) return undefined;

    const timeoutId = setTimeout(() => {
      setReadAccess(null);
      setState(PREVIEW_STATE.EXPIRED);
    }, readAccess.expiresInMs);

    return () => clearTimeout(timeoutId);
  }, [readAccess]);

  // "Tentar novamente" e "Solicitar novo acesso" refazem a consulta inteira.
  function retry() {
    setReadAccess(null);
    setState(PREVIEW_STATE.LOADING);
    setLoadCount((count) => count + 1);
  }
  const fullScreen = FULL_SCREEN_STATES[state];

  if (state === PREVIEW_STATE.LOADING || fullScreen) {
    return (
      <View style={styles.screen}>
        <ScrollView
          contentContainerStyle={styles.content}
          showsVerticalScrollIndicator={false}
        >
          <BackButton accessibilityLabel="Voltar para arquivos" onPress={leavePreview} />
          {state === PREVIEW_STATE.LOADING ? (
            <>
              <Text style={styles.title}>Carregando arquivo…</Text>
              <View style={styles.loadingContainer}>
                <Loading accessibilityLabel="Carregando arquivo" />
              </View>
            </>
          ) : (
            <>
              <Text style={styles.title}>Arquivo</Text>
              <FileStateMessage
                action={{
                  label: fullScreen.actionLabel,
                  onPress:
                    state === PREVIEW_STATE.EXPIRED || state === PREVIEW_STATE.ERROR
                      ? retry
                      : leavePreview,
                }}
                description={fullScreen.description}
                iconName={fullScreen.iconName}
                title={fullScreen.title}
                tone={fullScreen.tone}
              />
            </>
          )}
        </ScrollView>
      </View>
    );
  }

  const typeLabel = getContentTypeLabel(file.contentType);
  const uploadDate = formatFileDate(file.uploadedAt);

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <BackButton accessibilityLabel="Voltar para arquivos" onPress={leavePreview} />
        <Text style={styles.title}>{getFileDisplayName(file)}</Text>
        <View style={styles.metaRow}>
          <StatusBadge
            accessibilityLabel={`Tipo: ${typeLabel}`}
            background={CONTENT_TYPE_BADGE.background}
            color={CONTENT_TYPE_BADGE.color}
            label={typeLabel}
          />
          {file.status === FILE_STATUS.QUARANTINED ? (
            <StatusBadge
              background={QUARANTINED_BADGE.background}
              color={QUARANTINED_BADGE.color}
              label={QUARANTINED_BADGE.label}
            />
          ) : null}
          <Text style={styles.metaText}>Enviado em {uploadDate}</Text>
        </View>

        <View style={styles.previewCard}>
          {state === PREVIEW_STATE.READY && readAccess ? (
            <Image
              accessibilityLabel={`Pré-visualização de ${getFileDisplayName(file)}`}
              cachePolicy="none"
              contentFit="contain"
              onError={() => {
                // Sem o acesso, o temporizador de expiração não troca o erro
                // por "acesso expirado".
                setReadAccess(null);
                setState(PREVIEW_STATE.ERROR);
              }}
              source={{ uri: readAccess.url }}
              style={styles.previewImage}
            />
          ) : state === PREVIEW_STATE.QUARANTINED ? (
            <FileStateMessage
              compact
              description="A pré-visualização aparece quando o arquivo for liberado."
              iconName="clock"
              title="Arquivo em verificação"
              tone="warning"
            />
          ) : (
            <FileStateMessage
              compact
              description="Este formato não pode ser exibido aqui."
              iconName="image"
              title="Pré-visualização indisponível"
              tone="warning"
            />
          )}
        </View>

        <FileInfoCard
          rows={[
            { label: "Tipo", value: typeLabel },
            { label: "Enviado em", value: uploadDate },
            {
              label: "Enviado por",
              value: findUploaderName(file, uploaderOptions) ?? "Não identificado",
            },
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
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  title: { ...typography.h3, ...fontVariants.inter.bold, color: colors.text.input },
  accessButton: { borderRadius: 12 },
  loadingContainer: { minHeight: 280, alignItems: "center", justifyContent: "center" },
  metaRow: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 },
  metaText: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.subtle },
  previewCard: {
    padding: 16,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  previewImage: {
    width: "100%",
    aspectRatio: 1,
    borderRadius: 12,
    backgroundColor: colors.surface.tint,
  },
});
