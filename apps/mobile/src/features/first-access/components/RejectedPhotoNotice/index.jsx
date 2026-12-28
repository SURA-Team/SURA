import * as ImagePicker from "expo-image-picker";
import { useRef, useState } from "react";
import { Platform, StyleSheet } from "react-native";
import AppModal from "@/components/ui/AppModal";
import RegistrationAlert, { ALERT_TONES } from "@/features/first-access/components/RegistrationAlert";
import { markRejectedPhotoNoticeSeen } from "@/features/first-access/rejected-photo-notice";
import { updateMyProfile, uploadProfilePhoto } from "@/services/users/users-service";
import { colors } from "@/theme";

const SEND_STATE = Object.freeze({
  IDLE: "idle",
  SENDING: "sending",
  FAILED: "failed",
});

/**
 * Pop-up "Sua foto foi recusada" (USR 17.21), com o envio de uma foto nova:
 * "Enviando foto…" com os dois botões desabilitados (USR 17.23), pop-up
 * fechado no sucesso e, na falha, o alerta com "Tentar novamente" (USR 17.24,
 * DEC-084 q1). Quem o usa troca a `key` a cada foto, para recomeçar o estado.
 * `profile` traz `id`, `email` e o `photoFileId` recusado. Aberto pelo aviso
 * da central, `marksSeenOnClose` é `false`: o pop-up da abertura continua a
 * aparecer uma vez por foto (SPEC-040, cenário 5.2).
 */
export default function RejectedPhotoNotice({ profile, visible, onClose, marksSeenOnClose = true }) {
  const [sendState, setSendState] = useState(SEND_STATE.IDLE);
  // A foto escolhida e, depois do envio, o `fileId`: "Tentar novamente" repete
  // só o que falhou, sem pedir a foto de novo.
  const pendingRef = useRef(null);

  function close() {
    if (marksSeenOnClose) markRejectedPhotoNoticeSeen(profile?.id, profile?.photoFileId);
    onClose?.();
  }

  async function choosePhoto() {
    if (Platform.OS !== "web") {
      const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
      if (!permission.granted) return null;
    }
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      allowsEditing: true,
      aspect: [1, 1],
      quality: 0.8,
    });
    const [asset] = result.canceled ? [] : (result.assets ?? []);
    if (!asset) return null;
    return {
      uri: asset.uri,
      fileName: asset.fileName ?? null,
      fileSize: asset.fileSize ?? null,
      mimeType: asset.mimeType ?? null,
    };
  }

  async function send() {
    try {
      if (!pendingRef.current) {
        const file = await choosePhoto();
        // Escolha cancelada: o pop-up continua como estava.
        if (!file) return;
        pendingRef.current = { file };
      }

      setSendState(SEND_STATE.SENDING);
      const pending = pendingRef.current;
      // O tipo e o tamanho (FR-011) são conferidos pelo Serviço de Arquivos.
      if (!pending.fileId) pending.fileId = (await uploadProfilePhoto(pending.file)).fileId;
      // O contexto só serve ao mock; na API, o usuário vem do token.
      await updateMyProfile(
        { photoFileId: pending.fileId },
        { userId: profile?.id, email: profile?.email },
      );

      pendingRef.current = null;
      close();
    } catch (error) {
      // Arquivo recusado pelo tipo ou pelo tamanho (FR-011) nunca vai passar:
      // "Tentar novamente" abre a escolha de novo, em vez de repetir o mesmo.
      if (error?.code === "VALIDATION_ERROR") pendingRef.current = null;
      setSendState(SEND_STATE.FAILED);
    }
  }

  const isSending = sendState === SEND_STATE.SENDING;
  const hasFailed = sendState === SEND_STATE.FAILED;

  return (
    <AppModal
      visible={visible}
      iconBackgroundColor={colors.wireframe.stateWarningSurface}
      iconColor={colors.wireframe.stateWarningIcon}
      iconName="image"
      iconSize={32}
      title="Sua foto foi recusada"
      titleStyle={styles.title}
      description="A foto não passou na verificação. Envie outra para completar seu perfil."
      primaryAction={{
        label: isSending ? "Enviando foto…" : hasFailed ? "Tentar novamente" : "Enviar nova foto",
        disabled: isSending,
        // O envio cuida dos próprios estados; o AppModal não troca o cartão
        // pelo carregamento nem fecha sozinho.
        closeOnPress: false,
        onPress: () => {
          send();
        },
      }}
      // "Agora não" fecha por `onRequestClose`, que marca o aviso como visto.
      secondaryAction={{ label: "Agora não", disabled: isSending }}
      onRequestClose={isSending ? undefined : close}
    >
      {hasFailed ? (
        <RegistrationAlert
          description="Confira sua conexão e tente de novo. A foto anterior continua recusada."
          title="Não foi possível enviar a foto"
          tone={ALERT_TONES.DANGER}
        />
      ) : null}
    </AppModal>
  );
}

const styles = StyleSheet.create({
  title: { marginBottom: 16, color: colors.text.input },
});
