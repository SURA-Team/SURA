import * as Crypto from "expo-crypto";
import * as DocumentPicker from "expo-document-picker";
import * as ImagePicker from "expo-image-picker";
import { useCallback, useEffect, useRef, useState } from "react";
import { Platform, StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import PageHeading from "@/components/ui/PageHeading";
import StepProgress from "@/components/ui/StepProgress";
import FileDetailsStep from "@/features/files/components/FileDetailsStep";
import FileReviewStep, { REVIEW_PHASES } from "@/features/files/components/FileReviewStep";
import FileSelectStep from "@/features/files/components/FileSelectStep";
import FileSourceSheet, { FILE_SOURCES } from "@/features/files/components/FileSourceSheet";
import FileUploadResult from "@/features/files/components/FileUploadResult";
import {
  UPLOAD_ITEM_STATUS,
  UPLOAD_STEP,
  UPLOAD_STEPS,
  acceptedContentTypes,
  acceptedFormatGroups,
  addSelectedFiles,
  applyUploadItemUpdate,
  invalidNameItems,
  remainingUploadSlots,
  removeUploadItem,
  renamePhotos,
  sendUploadItems,
  toSelectedDocument,
  validateUploadItem,
} from "@/features/files/file-upload-model";
import {
  CAMERA_PERMISSION_ERROR,
  FILE_NAME_ERROR,
  GENERIC_VALIDATION_ERROR,
  PICKER_ERROR,
  photoName,
  fileStepContinueLabel,
  sendLabel,
  sizeRejectionAlert,
  typeRejectionAlert,
} from "@/features/files/file-upload-texts";
import useFileVerification from "@/features/files/useFileVerification";
import useHardwareBack from "@/hooks/useHardwareBack";
import {
  FILE_PURPOSES,
  getFileUploadPolicy,
  readLocalFileSize,
  sendFile,
} from "@/services/files/files-service";
import { colors, fontVariants } from "@/theme";

// Tempo estimado do envio, no indicador de etapas (ARQ 01.01; FR-001).
const UPLOAD_ESTIMATE = "cerca de 1 min";

let nextItemId = 0;
function makeItemId() {
  nextItemId += 1;
  return `item-${nextItemId}`;
}

/**
 * Acompanha a verificação de um item enviado (FR-011): uma consulta por
 * arquivo, que para quando a tela sai. Não desenha nada.
 */
function ItemVerification({ itemId, fileId, context, onChange }) {
  const verification = useFileVerification(fileId, context);
  const status = verification?.status;
  const isUnconfirmed = verification?.isUnconfirmed;

  useEffect(() => {
    if (status) onChange(itemId, { status, isUnconfirmed });
  }, [isUnconfirmed, itemId, onChange, status]);

  return null;
}

/**
 * Envio de arquivos em três etapas, Arquivo, Detalhes e Revisão, com o andamento,
 * a falha e o resultado da verificação de cada arquivo (SPEC-001, ARQ 01.01 a
 * 01.22 e 01.34). Até 10 arquivos por envio, enviados um por vez (pesquisa R11).
 *
 * "Cancelar" sai sem pop-up e sem rascunho (FR-014; `DEC-079` q2).
 *
 * @param {object} context contexto do usuário para o Serviço de Arquivos.
 * @param {() => void} onExit sai do envio ("Cancelar" e "Voltar" na primeira etapa).
 * @param {() => void} onViewFiles ação "Ver arquivos".
 * @param {(fileId: string) => void} onViewFile ação "Ver arquivo" (ARQ 01.20).
 */
export default function FileUploadFlow({
  context,
  onExit,
  onViewFiles,
  onViewFile,
  title = "Enviar arquivo",
  // Pasta de destino (`{ id, name }`) quando o envio começa dentro de uma pasta;
  // sem ela, o arquivo vai para "Arquivos fora de pastas" (SPEC-002, FR-021).
  folder = null,
}) {
  const [policy, setPolicy] = useState(null);
  const [step, setStep] = useState(UPLOAD_STEP.FILE);
  const [items, setItems] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [limitExceeded, setLimitExceeded] = useState(false);
  const [missingFile, setMissingFile] = useState(false);
  const [pickerError, setPickerError] = useState(null);
  const [nameErrors, setNameErrors] = useState({});
  const [stepError, setStepError] = useState(null);
  const [phase, setPhase] = useState(REVIEW_PHASES.REVIEW);
  const [isDone, setIsDone] = useState(false);
  const [verifications, setVerifications] = useState({});
  const [isForbiddenVisible, setIsForbiddenVisible] = useState(false);
  const [isSourceSheetVisible, setIsSourceSheetVisible] = useState(false);
  const isPickingRef = useRef(false);
  const isMountedRef = useRef(true);
  const abortRef = useRef(null);
  const scrollRef = useRef(null);
  // Um envio, um identificador: as novas tentativas mantêm o mesmo, e o
  // servidor junta os avisos dos arquivos num cartão só (SPEC-040, D5).
  const uploadBatchIdRef = useRef(null);

  const isSending = phase === REVIEW_PHASES.SENDING;
  const formatGroups = policy ? acceptedFormatGroups(policy, FILE_PURPOSES.GENERAL) : [];

  useEffect(() => {
    isMountedRef.current = true;
    getFileUploadPolicy().then((loaded) => {
      if (isMountedRef.current) setPolicy(loaded);
    });
    return () => {
      isMountedRef.current = false;
      // Sair da tela interrompe o envio em andamento (FR-014).
      abortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo?.({ y: 0, animated: false });
  }, [step, isDone]);

  const handleVerification = useCallback((itemId, verification) => {
    setVerifications((current) => ({ ...current, [itemId]: verification }));
  }, []);

  function reset() {
    setStep(UPLOAD_STEP.FILE);
    setItems([]);
    setAlerts([]);
    setLimitExceeded(false);
    setMissingFile(false);
    setPickerError(null);
    setNameErrors({});
    setStepError(null);
    setPhase(REVIEW_PHASES.REVIEW);
    setIsDone(false);
    setVerifications({});
    uploadBatchIdRef.current = null;
  }

  const goBack = useCallback(() => {
    if (isSending) return;
    if (isDone || step === UPLOAD_STEP.FILE) onExit();
    else setStep(step - 1);
  }, [isDone, isSending, onExit, step]);

  useHardwareBack(
    useCallback(() => {
      goBack();
      return true;
    }, [goBack]),
  );

  // Marca a recusa pela política em cada arquivo escolhido. Uma escolha sem
  // nenhum arquivo aceito vira o aviso do ARQ 01.08 ou 01.09, e os recusados
  // não ficam na lista; com algum aceito, eles ficam marcados (ARQ 01.12).
  function applySelection(selectedFiles) {
    const added = addSelectedFiles(
      items.filter((item) => !item.rejection),
      selectedFiles,
      makeItemId,
    );
    const previousRejected = items.filter((item) => item.rejection);
    const marked = added.items.map((item) => ({
      ...item,
      rejection: validateUploadItem(item, policy, FILE_PURPOSES.GENERAL),
    }));
    const next = [...marked.filter((item) => !item.rejection), ...previousRejected, ...marked.filter((item) => item.rejection)];
    const accepted = next.filter((item) => !item.rejection);

    setLimitExceeded(added.limitExceeded);
    setMissingFile(false);

    if (accepted.length === 0) {
      const rejected = next.filter((item) => item.rejection);
      const byType = rejected.filter((item) => item.rejection.kind === "type");
      const bySize = rejected.filter((item) => item.rejection.kind === "size");
      setAlerts(
        [
          byType.length
            ? typeRejectionAlert(byType.map((item) => item.file.fileName), formatGroups)
            : null,
          bySize.length ? sizeRejectionAlert(bySize.map((item) => item.file), formatGroups) : null,
        ].filter(Boolean),
      );
      setItems([]);
      return;
    }

    setAlerts([]);
    setItems(next);
  }

  // "Selecionar arquivos" abre a folha com a origem (T040).
  function handlePick() {
    if (!isPickingRef.current) setIsSourceSheetVisible(true);
  }

  /** Abre o seletor da origem e devolve os itens escolhidos, ou `null`. */
  async function launchPicker(source) {
    if (source === FILE_SOURCES.FILES) {
      const types = policy ? acceptedContentTypes(policy, FILE_PURPOSES.GENERAL) : [];
      return DocumentPicker.getDocumentAsync({
        type: types.length > 0 ? types : "*/*",
        multiple: true,
        // No Android, o endereço `content://` do sistema, sem cópia: o `File` do
        // `expo-file-system` lê e envia esse endereço, e no Expo Go a cópia vai
        // para o cache do próprio Expo Go, que o `File` não lê (`exists` falso).
        // Também evita copiar até 25 MB antes do envio.
        copyToCacheDirectory: Platform.OS !== "android",
      });
    }
    if (source === FILE_SOURCES.LIBRARY) {
      // A galeria limita a escolha às vagas que restam até 10 (M6); o corte do
      // `addSelectedFiles` vale onde o sistema não aplica o limite. Com 0 vagas,
      // o seletor aceitaria qualquer quantidade, então o mínimo é 1.
      const accepted = items.filter((item) => !item.rejection);
      return ImagePicker.launchImageLibraryAsync({
        mediaTypes: ["images"],
        allowsMultipleSelection: true,
        selectionLimit: Math.max(1, remainingUploadSlots(accepted)),
        orderedSelection: true,
      });
    }
    const permission = await ImagePicker.requestCameraPermissionsAsync();
    if (!permission.granted) {
      setPickerError(CAMERA_PERMISSION_ERROR);
      return null;
    }
    return ImagePicker.launchCameraAsync({ mediaTypes: ["images"], quality: 0.8 });
  }

  async function pickFrom(source) {
    if (isPickingRef.current) return;
    isPickingRef.current = true;
    setPickerError(null);

    try {
      const result = await launchPicker(source);
      if (!result || result.canceled || !result.assets?.length) return;

      // O seletor nem sempre informa o tamanho; sem ele, o próprio arquivo o
      // informa, para a recusa por tamanho acontecer já nesta etapa.
      const selected = await Promise.all(
        result.assets.map(async (asset) => {
          const file = toSelectedDocument(asset);
          return file.sizeBytes === null
            ? { ...file, sizeBytes: await readLocalFileSize(file.uri) }
            : file;
        }),
      );
      // Fotos da galeria e da câmera chegam sem nome legível.
      const named =
        source === FILE_SOURCES.FILES
          ? selected
          : renamePhotos(
              selected,
              photoName(new Date()),
              items.map((item) => item.name.trim()),
            );
      if (isMountedRef.current) applySelection(named);
    } catch {
      if (isMountedRef.current) setPickerError(PICKER_ERROR);
    } finally {
      isPickingRef.current = false;
    }
  }

  function handleRemove(itemId) {
    const next = removeUploadItem(items, itemId);
    setLimitExceeded(false);
    // Sem nenhum aceito, os recusados também saem.
    setItems(next.some((item) => !item.rejection) ? next : []);
  }

  function goToDetails() {
    const accepted = items.filter((item) => !item.rejection);
    if (accepted.length === 0) {
      setMissingFile(true);
      return;
    }
    // Os recusados ficam de fora do envio (ARQ 01.12).
    setItems(accepted);
    setAlerts([]);
    setLimitExceeded(false);
    setStep(UPLOAD_STEP.DETAILS);
  }

  function goToReview() {
    const invalid = invalidNameItems(items);
    setNameErrors(Object.fromEntries(invalid.map((item) => [item.id, FILE_NAME_ERROR])));
    if (invalid.length > 0) return;
    setStepError(null);
    setStep(UPLOAD_STEP.REVIEW);
  }

  function handleNameChange(itemId, name) {
    setItems((current) => applyUploadItemUpdate(current, itemId, { name }));
    setNameErrors((current) => ({ ...current, [itemId]: undefined }));
  }

  async function handleSend() {
    if (isSending) return;
    setPhase(REVIEW_PHASES.SENDING);
    const controller = new AbortController();
    abortRef.current = controller;
    uploadBatchIdRef.current ??= Crypto.randomUUID();
    const uploadBatchId = uploadBatchIdRef.current;

    let latest = items;
    await sendUploadItems(items, {
      send: (item, options) =>
        sendFile(
          {
            uri: item.file.uri,
            name: item.name.trim(),
            contentType: item.file.contentType,
            sizeBytes: item.file.sizeBytes,
            purpose: FILE_PURPOSES.GENERAL,
            folderId: folder?.id,
            uploadBatchId,
          },
          context,
          { ...options, signal: controller.signal },
        ),
      onUpdate: (itemId, patch) => {
        latest = applyUploadItemUpdate(latest, itemId, patch);
        if (isMountedRef.current) setItems(latest);
      },
      shouldContinue: () => isMountedRef.current,
    });
    if (!isMountedRef.current) return;

    const failed = latest.filter((item) => item.status === UPLOAD_ITEM_STATUS.FAILED);
    if (failed.length === 0) {
      setPhase(REVIEW_PHASES.REVIEW);
      setIsDone(true);
      return;
    }

    const codes = new Set(failed.map((item) => item.error?.code));
    // O cliente HTTP já levou o app ao login; a tela não mostra outro erro.
    if (codes.has("SESSION_ENDED")) return;
    if (codes.has("FORBIDDEN")) {
      setPhase(REVIEW_PHASES.REVIEW);
      setIsForbiddenVisible(true);
      return;
    }

    const refused = failed.filter((item) => item.error?.code === "VALIDATION_ERROR");
    if (refused.length > 0) {
      setPhase(REVIEW_PHASES.REVIEW);
      const fields = refused.map((item) => item.error.field);
      if (fields.some((field) => field === "contentType" || field === "sizeBytes")) {
        // O servidor recusou o tipo ou o tamanho: o arquivo volta marcado.
        setItems(
          latest.map((item) =>
            refused.includes(item) && ["contentType", "sizeBytes"].includes(item.error.field)
              ? { ...item, rejection: { kind: item.error.field === "sizeBytes" ? "size" : "type" } }
              : item,
          ),
        );
        setStep(UPLOAD_STEP.FILE);
      } else if (fields.every((field) => field === "name")) {
        setNameErrors(Object.fromEntries(refused.map((item) => [item.id, FILE_NAME_ERROR])));
        setStep(UPLOAD_STEP.DETAILS);
      } else {
        setStepError(GENERIC_VALIDATION_ERROR);
        setStep(UPLOAD_STEP.DETAILS);
      }
      return;
    }

    setPhase(REVIEW_PHASES.FAILED);
  }

  function handleStepPress(index) {
    if (!isSending && index < step) setStep(index);
  }

  const sentItems = items.filter((item) => item.fileId);
  const watchers = sentItems.map((item) => (
    <ItemVerification
      context={context}
      fileId={item.fileId}
      itemId={item.id}
      key={item.fileId}
      onChange={handleVerification}
    />
  ));

  if (isDone) {
    const isMultiple = items.length > 1;
    return (
      <View style={styles.screen}>
        {watchers}
        <KeyboardAwareScrollView
          ref={scrollRef}
          contentContainerStyle={styles.content}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          <FileUploadResult
            items={items}
            onSendAnother={reset}
            onViewFile={onViewFile}
            onViewFiles={onViewFiles}
            verifications={verifications}
          />
        </KeyboardAwareScrollView>
        {isMultiple ? (
          <View style={styles.actionBar}>
            <View style={[styles.actions, styles.actionsStacked]}>
              <Button
                label="Enviar outros arquivos"
                onPress={reset}
                size={BUTTON_SIZES.LARGE}
                style={styles.stackedAction}
                textStyle={styles.actionText}
              />
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label="Ver arquivos"
                onPress={onViewFiles}
                size={BUTTON_SIZES.LARGE}
                style={styles.stackedAction}
                textStyle={styles.actionText}
              />
            </View>
          </View>
        ) : null}
      </View>
    );
  }

  const acceptedCount = items.filter((item) => !item.rejection).length;
  const failedCount = items.filter((item) => item.status === UPLOAD_ITEM_STATUS.FAILED).length;
  const isPartialFailure = phase === REVIEW_PHASES.FAILED && items.length > 1;

  const footer = {
    [UPLOAD_STEP.FILE]: {
      secondary: { label: "Cancelar", onPress: onExit },
      primary: {
        label: fileStepContinueLabel({
          acceptedCount,
          hasRejected: acceptedCount < items.length,
          limitExceeded,
        }),
        onPress: goToDetails,
      },
    },
    [UPLOAD_STEP.DETAILS]: {
      secondary: { label: "Voltar", onPress: goBack },
      primary: { label: "Continuar: Revisão", onPress: goToReview },
    },
    [UPLOAD_STEP.REVIEW]: {
      secondary: isPartialFailure
        ? { label: "Ver arquivos", onPress: onViewFiles }
        : { label: "Voltar", onPress: goBack },
      primary: {
        label: isSending
          ? "Enviando…"
          : phase === REVIEW_PHASES.FAILED
            ? isPartialFailure
              ? `Tentar novamente (${failedCount})`
              : "Tentar novamente"
            : sendLabel(items.length),
        onPress: handleSend,
      },
    },
  }[step];

  return (
    <View style={styles.screen}>
      {watchers}
      <KeyboardAwareScrollView
        ref={scrollRef}
        contentContainerStyle={[styles.content, styles.stepContent]}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        {/* O "Voltar" continua visível durante o envio, como no ARQ 01.13, mas
            o goBack não age enquanto ele não termina. */}
        <PageHeading onBack={goBack} title={title} variant="frame" />
        <StepProgress
          currentStep={step}
          estimate={UPLOAD_ESTIMATE}
          onStepPress={handleStepPress}
          steps={UPLOAD_STEPS}
        />

        {step === UPLOAD_STEP.FILE ? (
          <FileSelectStep
            alerts={alerts}
            formatGroups={formatGroups}
            items={items}
            limitExceeded={limitExceeded}
            missingFile={missingFile}
            onPick={handlePick}
            onRemove={handleRemove}
            pickerError={pickerError}
          />
        ) : step === UPLOAD_STEP.DETAILS ? (
          <FileDetailsStep
            folderName={folder?.name}
            items={items}
            nameErrors={nameErrors}
            onNameChange={handleNameChange}
            stepError={stepError}
          />
        ) : (
          <FileReviewStep items={items} phase={phase} />
        )}
      </KeyboardAwareScrollView>

      {/* Barra de ação fixa enquanto a etapa rola (ARQ 01.01). Durante o envio,
          as duas ações ficam bloqueadas (ARQ 01.13). */}
      <View style={styles.actionBar}>
        <View style={styles.actions}>
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            disabled={isSending}
            label={footer.secondary.label}
            onPress={footer.secondary.onPress}
            size={BUTTON_SIZES.LARGE}
            style={[styles.secondaryAction, isSending && styles.sendingSecondary]}
            textStyle={[styles.actionText, isSending && styles.sendingText]}
          />
          <Button
            disabled={isSending}
            label={footer.primary.label}
            onPress={footer.primary.onPress}
            shrinkLabel
            size={BUTTON_SIZES.LARGE}
            style={[styles.primaryAction, isSending && styles.sendingAction]}
            textStyle={[styles.actionText, isSending && styles.sendingText]}
          />
        </View>
      </View>

      <FileSourceSheet
        onClose={() => setIsSourceSheetVisible(false)}
        onSelect={pickFrom}
        visible={isSourceSheetVisible}
      />

      <AppModal
        description="Você não tem permissão para enviar arquivos."
        iconBackgroundColor={colors.palette.grey[100]}
        iconColor={colors.palette.grey[900]}
        iconName="lock"
        iconSize={32}
        onRequestClose={() => setIsForbiddenVisible(false)}
        primaryAction={{ label: "Entendi" }}
        title="Sem permissão para enviar"
        titleSingleLine
        titleStyle={styles.modalTitle}
        visible={isForbiddenVisible}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    paddingBottom: 20,
    gap: 16,
  },
  // Com o "Voltar", que já tem 13 acima do texto (ARQ 01.01); o resultado fica com 24.
  stepContent: { paddingTop: 11 },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 8,
  },
  actions: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  actionsStacked: { flexDirection: "column", alignItems: "stretch" },
  secondaryAction: { alignSelf: "auto", paddingHorizontal: 12 },
  primaryAction: { flex: 1, alignSelf: "auto", borderRadius: 12 },
  stackedAction: { alignSelf: "stretch", borderRadius: 12 },
  sendingAction: {
    backgroundColor: colors.palette.grey[200],
    borderColor: colors.palette.grey[200],
    opacity: 1,
  },
  sendingSecondary: { opacity: 1 },
  sendingText: { color: colors.palette.grey[400] },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16 },
  // Título do pop-up "Sem permissão para enviar" como no ARQ 01.17.
  modalTitle: { ...fontVariants.inter.bold, fontSize: 22, lineHeight: 32 },
});
