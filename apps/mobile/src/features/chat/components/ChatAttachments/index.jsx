import * as DocumentPicker from "expo-document-picker";
import * as ImagePicker from "expo-image-picker";
import { useCallback, useEffect, useRef, useState } from "react";
import { Platform } from "react-native";
import AttachMenu, { AttachPermissionModal } from "@/features/chat/components/AttachMenu";
import AttachmentPreview from "@/features/chat/components/AttachmentPreview";
import ImageViewer from "@/features/chat/components/ImageViewer";
import VoiceRecorder, { isRecorderActive } from "@/features/chat/components/VoiceRecorder";
import {
  ATTACH_OPTION,
  acceptedTypesOf,
  albumOf,
  attachOptionsOf,
  canRecordOnThisDevice,
  localRejectionOf,
  remainingAlbumSlots,
} from "@/features/chat/attachment-model";
import { counterpartNameOf } from "@/features/chat/conversation-presentation";
import { formatReceiptTime } from "@/features/chat/message-info-model";
import useVoiceRecorder from "@/features/chat/useVoiceRecorder";
import { VOICE_RECORDER_STATUS } from "@/features/chat/voice-recorder-model";
import { toSelectedDocument } from "@/features/files/file-upload-model";
import { MESSAGE_ATTACHMENT_TYPE } from "@/services/chat/chat-types";
import { getFileUploadPolicy, IMAGES_ONLY_POLICY } from "@/services/files/files-service";

// Anexar na conversa (SPEC-029, T029, T038 e T046): a folha "Anexar", a
// câmera, a galeria e o documento, a prévia e o álbum, a tela cheia, o
// gravador e os pop-ups de permissão. A tela da conversa usa o hook e põe a
// camada (`ChatAttachmentLayer`) uma vez.

/**
 * Tempo para o seletor de fotos sair da tela do iPhone. O Expo entrega a foto antes de fechá-lo e não avisa
 * quando ele saiu; pedida nesse meio tempo, a prévia, que é outra janela, poderia ser recusada.
 */
const PICKER_EXIT_MS = 500;

/** O arquivo escolhido no formato do envio (`sendAttachments`). */
function itemOf(asset) {
  const selected = toSelectedDocument(asset);
  return { uri: selected.uri, name: selected.fileName, contentType: selected.contentType, sizeBytes: selected.sizeBytes };
}

/**
 * @param {{ enabled: boolean, context: object, isOffline: boolean, viewerId?: string,
 *   sendAttachments: (input: object) => boolean, replyTo?: object | null, onSent?: () => void }} options
 *   `enabled`: quem pode escrever e tem `files.chatAttachments.create` (pesquisa, R9).
 */
export function useChatAttachments({ enabled, context, isOffline, viewerId, sendAttachments, replyTo, onSent }) {
  const [policy, setPolicy] = useState(IMAGES_ONLY_POLICY);
  const [isMenuOpen, setMenuOpen] = useState(false);
  const [images, setImages] = useState([]);
  const [viewer, setViewer] = useState(null);
  const [permission, setPermission] = useState(null);
  // Tentou anexar sem conexão: a faixa do CHAT 29.14.
  const [offlineAttempt, setOfflineAttempt] = useState(false);
  const pickingRef = useRef(false);
  // Opção tocada na folha, à espera de a folha sair da tela (só no iPhone).
  const pendingOptionRef = useRef(null);
  const recorder = useVoiceRecorder();

  useEffect(() => {
    if (!enabled) return undefined;
    let active = true;
    getFileUploadPolicy(context)
      .then((loaded) => active && setPolicy(loaded))
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [enabled, context]);

  // A conexão voltou: a tentativa sem conexão deixa de valer.
  const [lastOffline, setLastOffline] = useState(isOffline);
  if (lastOffline !== isOffline) {
    setLastOffline(isOffline);
    if (!isOffline) setOfflineAttempt(false);
  }

  // Microfone negado: o pop-up do CHAT 29.13.
  const shownPermission = recorder.status === VOICE_RECORDER_STATUS.DENIED ? "microphone" : permission;

  const menu = attachOptionsOf(policy);
  const audioAvailable =
    canRecordOnThisDevice() && acceptedTypesOf(policy, MESSAGE_ATTACHMENT_TYPE.AUDIO).length > 0;

  const send = useCallback(
    (input) => {
      const sent = sendAttachments({ ...input, ...(replyTo ? { replyTo } : {}) });
      if (sent) onSent?.();
      return sent;
    },
    [sendAttachments, replyTo, onSent],
  );

  /** Imagens escolhidas: recusa local ou prévia (CHAT 29.02, 29.03 e 29.07). */
  const acceptImages = useCallback(
    async (assets) => {
      const items = albumOf(assets.map(itemOf));
      const rejected = items.find((item) => localRejectionOf(item, policy, MESSAGE_ATTACHMENT_TYPE.IMAGE));
      if (rejected) {
        send({
          kind: MESSAGE_ATTACHMENT_TYPE.IMAGE,
          items: [rejected],
          rejection: localRejectionOf(rejected, policy, MESSAGE_ATTACHMENT_TYPE.IMAGE),
        });
        return;
      }
      if (Platform.OS === "ios" && images.length === 0) {
        await new Promise((resolve) => setTimeout(resolve, PICKER_EXIT_MS));
      }
      setImages((current) => albumOf([...current, ...items]));
    },
    [images.length, policy, send],
  );

  const pick = useCallback(
    async (option) => {
      if (pickingRef.current) return;
      pickingRef.current = true;
      setMenuOpen(false);
      try {
        if (option === ATTACH_OPTION.AUDIO) {
          await recorder.start();
          return;
        }
        if (option === ATTACH_OPTION.CAMERA) {
          const granted = (await ImagePicker.requestCameraPermissionsAsync())?.granted;
          if (!granted) {
            setPermission("camera");
            return;
          }
          const result = await ImagePicker.launchCameraAsync({ mediaTypes: ["images"], quality: 0.8 });
          if (!result?.canceled && result?.assets?.length) await acceptImages(result.assets.slice(0, 1));
          return;
        }
        if (option === ATTACH_OPTION.GALLERY) {
          const result = await ImagePicker.launchImageLibraryAsync({
            mediaTypes: ["images"],
            allowsMultipleSelection: true,
            selectionLimit: remainingAlbumSlots(images.length),
            orderedSelection: true,
          });
          if (!result?.canceled && result?.assets?.length) await acceptImages(result.assets);
          return;
        }
        if (option === ATTACH_OPTION.DOCUMENT) {
          const result = await DocumentPicker.getDocumentAsync({
            type: "*/*",
            multiple: false,
            copyToCacheDirectory: Platform.OS !== "android",
          });
          if (result?.canceled || !result?.assets?.length) return;
          const item = itemOf(result.assets[0]);
          const rejection = localRejectionOf(item, policy, MESSAGE_ATTACHMENT_TYPE.DOCUMENT);
          send({ kind: MESSAGE_ATTACHMENT_TYPE.DOCUMENT, items: [item], ...(rejection ? { rejection } : {}) });
        }
      } catch {
        // O seletor fechou com erro: nada foi escolhido.
      } finally {
        pickingRef.current = false;
      }
    },
    [acceptImages, images.length, policy, recorder, send],
  );

  const openMenu = useCallback(() => {
    if (isOffline) {
      setOfflineAttempt(true);
      return;
    }
    // A prévia da foto escolhida ainda vai abrir: a folha ficaria na frente dela.
    if (pickingRef.current) return;
    pendingOptionRef.current = null;
    setMenuOpen(true);
  }, [isOffline]);

  /** No iPhone, uma janela não abre enquanto outra fecha: o seletor espera o `onDismiss` da folha. */
  const chooseOption = useCallback(
    (option) => {
      if (Platform.OS !== "ios") {
        pick(option);
        return;
      }
      if (!pendingOptionRef.current) pendingOptionRef.current = option;
      setMenuOpen(false);
    },
    [pick],
  );

  const handleMenuDismiss = useCallback(() => {
    const option = pendingOptionRef.current;
    pendingOptionRef.current = null;
    if (option) pick(option);
  }, [pick]);

  const startRecording = useCallback(() => {
    if (isOffline) {
      setOfflineAttempt(true);
      return;
    }
    pick(ATTACH_OPTION.AUDIO);
  }, [isOffline, pick]);

  const sendRecording = useCallback(
    (recording) => {
      send({
        kind: MESSAGE_ATTACHMENT_TYPE.AUDIO,
        items: [{ uri: recording.uri, name: recording.name, contentType: recording.contentType, durationSeconds: recording.durationSeconds }],
      });
    },
    [send],
  );

  const openImage = useCallback(
    ({ message, url }) => {
      setViewer({
        url,
        authorName: message.author?.id === viewerId ? "Você" : counterpartNameOf(message.author),
        when: formatReceiptTime(message.createdAt),
        caption: message.body ?? null,
      });
    },
    [viewerId],
  );

  return {
    enabled,
    menu,
    isMenuOpen,
    closeMenu: () => setMenuOpen(false),
    chooseOption,
    handleMenuDismiss,
    images,
    addMoreImages: () => pick(ATTACH_OPTION.GALLERY),
    closePreview: () => setImages([]),
    sendImages: (caption) => {
      const items = images;
      setImages([]);
      if (items.length) send({ kind: MESSAGE_ATTACHMENT_TYPE.IMAGE, items, caption });
    },
    viewer,
    openImage,
    closeViewer: () => setViewer(null),
    permission: shownPermission,
    closePermission: () => {
      setPermission(null);
      recorder.dismissDenied();
    },
    recorder,
    offlineAttempt: isOffline && offlineAttempt,
    // Para o `Composer` (`attachments`).
    composer: enabled
      ? {
          onAttach: openMenu,
          onRecordAudio: audioAvailable ? startRecording : undefined,
          recorder: isRecorderActive(recorder) ? <VoiceRecorder onSend={sendRecording} recorder={recorder} /> : null,
        }
      : undefined,
  };
}

/** As folhas e telas de anexo da conversa. */
export function ChatAttachmentLayer({ attach, conversationTitle }) {
  // A tela cheia (CHAT 29.08) é de todo participante: quem não pode anexar
  // também abre a imagem que recebeu (História 1, cenário 6).
  const viewer = (
    <ImageViewer
      authorName={attach.viewer?.authorName}
      caption={attach.viewer?.caption}
      onClose={attach.closeViewer}
      url={attach.viewer?.url}
      visible={Boolean(attach.viewer)}
      when={attach.viewer?.when}
    />
  );
  if (!attach.enabled) return viewer;

  return (
    <>
      <AttachMenu
        onClose={attach.closeMenu}
        onDismiss={attach.handleMenuDismiss}
        onSelect={attach.chooseOption}
        options={attach.menu.options}
        showsSoonNote={attach.menu.showsSoonNote}
        visible={attach.isMenuOpen}
      />
      <AttachmentPreview
        conversationTitle={conversationTitle}
        images={attach.images}
        onAddMore={attach.addMoreImages}
        onClose={attach.closePreview}
        onSend={attach.sendImages}
        visible={attach.images.length > 0}
      />
      {viewer}
      <AttachPermissionModal kind={attach.permission} onClose={attach.closePermission} />
    </>
  );
}
