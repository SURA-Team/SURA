import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import EmergencyAccessForm, { EMERGENCY_REASON_ERROR } from "@/features/files/components/EmergencyAccessForm";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import useHardwareBack from "@/hooks/useHardwareBack";
import { openFolderEmergencyAccess } from "@/services/files/folders-service";
import { colors, fontVariants } from "@/theme";

/**
 * Acesso de emergência do `admin` (SPEC-002, US5; ARQ 02.36 a 02.39 e 02.42).
 * Aberto, a tela volta para a pasta, que mostra o tempo restante (ARQ 02.40) e o
 * fim do acesso (ARQ 02.41). Quem não é `admin` recebe a recusa do servidor e vê
 * o ARQ 02.42.
 */
export default function FolderEmergencyScreen() {
  const params = useLocalSearchParams();
  const folderId = String(params.id ?? "");
  const folderName = params.name ? String(params.name) : "Pasta";
  const context = useFileServiceContext();
  const [reason, setReason] = useState("");
  const [error, setError] = useState(null);
  const [opening, setOpening] = useState(false);
  const [failed, setFailed] = useState(false);
  const [forbidden, setForbidden] = useState(false);

  const goBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/files");
    return true;
  }, []);
  useHardwareBack(goBack);

  function openFolder() {
    router.replace({ pathname: "/files/folders/[id]", params: { id: folderId, name: folderName } });
  }

  async function submit() {
    const trimmed = reason.trim();
    setFailed(false);
    if (!trimmed) {
      setError(EMERGENCY_REASON_ERROR);
      return;
    }
    setError(null);
    setOpening(true);
    try {
      await openFolderEmergencyAccess(folderId, { reason: trimmed }, context);
      openFolder();
    } catch (failure) {
      if (failure?.code === "EMERGENCY_ACCESS_ALREADY_OPEN") openFolder();
      else if (failure?.code === "FOLDER_ACCESS_DENIED" || failure?.code === "FORBIDDEN") setForbidden(true);
      else if (failure?.code === "VALIDATION_ERROR") setError(EMERGENCY_REASON_ERROR);
      else setFailed(true);
    } finally {
      setOpening(false);
    }
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView contentContainerStyle={styles.content} extraBottomInset={24}>
        <View style={styles.heading}>
          <BackButton onPress={goBack} style={styles.back} variant="frame" />
          <Text accessibilityRole="header" style={styles.title}>
            Acesso de emergência
          </Text>
          <Text style={styles.lead}>{`Para manutenção da pasta ${folderName}.`}</Text>
        </View>
        <EmergencyAccessForm
          error={error}
          failed={failed}
          onChangeReason={(text) => {
            setReason(text);
            if (error && text.trim()) setError(null);
          }}
          reason={reason}
        />
      </KeyboardAwareScrollView>

      <View style={styles.footer}>
        <Pressable accessibilityRole="button" disabled={opening} onPress={goBack} style={styles.cancel}>
          <Text style={[styles.cancelText, opening && styles.disabledText]}>Cancelar</Text>
        </Pressable>
        <Button
          label={failed ? "Tentar novamente" : "Abrir acesso"}
          loading={opening}
          loadingLabel="Abrindo…"
          onPress={submit}
          size={BUTTON_SIZES.LARGE}
          style={styles.submit}
        />
      </View>

      <AppModal
        description="Só o administrador do sistema pode abrir o acesso de emergência."
        iconBackground={colors.palette.grey[100]}
        iconName="lock"
        iconSize={28}
        onRequestClose={() => setForbidden(false)}
        primaryAction={{
          label: "Entendi",
          onPress: () => {
            setForbidden(false);
            goBack();
          },
        }}
        title="Sem permissão para o acesso de emergência"
        visible={forbidden}
      />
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
    gap: 16,
  },
  heading: { gap: 4 },
  // "Voltar" do ARQ 02.36: linha de 44, com 13 acima e 8 abaixo do texto.
  back: { minHeight: 44, paddingTop: 13, paddingBottom: 8, gap: 6 },
  title: { ...fontVariants.inter.bold, fontSize: 22, lineHeight: 32, color: colors.palette.grey[900] },
  lead: { ...fontVariants.inter.regular, fontSize: 14, lineHeight: 20, color: colors.palette.grey[500] },
  footer: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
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
  cancel: { minHeight: 48, justifyContent: "center", paddingHorizontal: 12 },
  cancelText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20, color: colors.brand.primary },
  disabledText: { opacity: 0.5 },
  submit: { flex: 1, borderRadius: 12 },
});
