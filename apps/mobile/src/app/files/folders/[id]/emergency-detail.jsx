import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import {
  describeEmergencyFootnote,
  describeEmergencyLead,
  describeEmergencyStatus,
  formatEmergencyMoment,
} from "@/features/files/folder-model";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import useHardwareBack from "@/hooks/useHardwareBack";
import { getFolder, getFolderEmergencyAccess } from "@/services/files/folders-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Detalhe do acesso de emergência, aberto pelo aviso aos responsáveis (SPEC-002,
 * FR-018; ARQ 02.44). Quem pode ver é o servidor que decide: só os responsáveis
 * da unidade dona e quem abriu.
 */
export default function FolderEmergencyDetailScreen() {
  const params = useLocalSearchParams();
  const folderId = String(params.id ?? "");
  const emergencyAccessId = String(params.emergencyAccessId ?? "");
  const context = useFileServiceContext();
  const [data, setData] = useState(null);
  const [failure, setFailure] = useState(null);
  const [now, setNow] = useState(Date.now);

  const goBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/files");
    return true;
  }, []);
  useHardwareBack(goBack);

  const load = useCallback(() => {
    let isCurrent = true;
    setFailure(null);
    setData(null);
    Promise.all([
      getFolderEmergencyAccess(folderId, emergencyAccessId, context),
      getFolder(folderId, context),
    ])
      .then(([access, folder]) => isCurrent && setData({ access, folder }))
      .catch((error) => isCurrent && setFailure(error));
    return () => {
      isCurrent = false;
    };
  }, [context, emergencyAccessId, folderId]);

  useFocusEffect(load);

  // O tempo que falta diminui com a tela aberta, e o acesso encerra na hora do prazo. A hora fica
  // no estado: o React Compiler só refaz a conta da situação quando algo que ela recebe muda.
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  const unavailable = failure?.status === 403 || failure?.status === 404;
  const status = data ? describeEmergencyStatus(data.access.expiresAt, now) : null;

  function renderState() {
    if (!failure) return <SkeletonList label="Carregando o acesso de emergência…" />;
    return unavailable ? (
      <StateCard
        action={{ label: "Voltar para Arquivos", onPress: () => router.replace("/files") }}
        description="Ele pode ter sido removido, ou você não é mais responsável por esta pasta."
        icon="lock"
        title="Este acesso não está disponível"
        tone={STATE_CARD_TONES.NEUTRAL}
      />
    ) : (
      <StateCard
        action={{ label: "Tentar novamente", onPress: load }}
        description="Confira sua internet e tente novamente."
        icon="alert-triangle"
        title="Não foi possível abrir o acesso"
        tone={STATE_CARD_TONES.WARNING}
      />
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <BackButton onPress={goBack} />
        <View style={styles.heading}>
          <Text accessibilityRole="header" style={styles.title}>
            Acesso de emergência
          </Text>
          {data ? <Text style={styles.lead}>{describeEmergencyLead(data.folder.ownerUnit)}</Text> : null}
        </View>

        {data ? (
          <>
            <View style={styles.card}>
              <Text accessibilityRole="header" style={styles.cardTitle}>
                {data.folder.name}
              </Text>
              <View style={styles.summary}>
                <Row label="Aberto por" value={data.access.openedByName ?? "Administrador do sistema"} />
                <Row label="Início" value={formatEmergencyMoment(data.access.openedAt)} />
                <Row label="Termina" value={formatEmergencyMoment(data.access.expiresAt)} />
                <Row label="Situação" value={status.label} valueStyle={status.active && styles.open} />
              </View>
            </View>
            <View style={styles.card}>
              <Text accessibilityRole="header" style={styles.cardTitle}>
                Motivo
              </Text>
              <Text style={styles.text}>{data.access.reason}</Text>
            </View>
            <Text style={styles.text}>{describeEmergencyFootnote(data.folder.ownerUnit)}</Text>
          </>
        ) : (
          renderState()
        )}
      </ScrollView>

      {data ? (
        <View style={styles.actionBar}>
          <Button
            label="Ver pasta"
            onPress={() =>
              router.push({ pathname: "/files/folders/[id]", params: { id: folderId, name: data.folder.name } })
            }
            size={BUTTON_SIZES.LARGE}
            style={styles.actionButton}
          />
        </View>
      ) : null}
    </View>
  );
}

function Row({ label, value, valueStyle }) {
  return (
    <View accessible style={styles.row}>
      <Text style={styles.text}>{label}</Text>
      <Text style={[styles.value, valueStyle]}>{value}</Text>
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
    paddingTop: 16,
    paddingBottom: 24,
    gap: 16,
  },
  heading: { gap: 4 },
  title: { ...typography.h4, ...fontVariants.inter.bold, color: colors.text.primary },
  lead: { ...fontVariants.inter.regular, fontSize: 14, lineHeight: 20, color: colors.text.subtle },
  card: {
    gap: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  cardTitle: { ...fontVariants.inter.bold, fontSize: 16, color: colors.text.primary },
  summary: { gap: 8 },
  row: { flexDirection: "row", alignItems: "flex-start", justifyContent: "space-between", gap: 12 },
  text: { ...fontVariants.inter.regular, fontSize: 13, lineHeight: 19, color: colors.text.subtle },
  value: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    textAlign: "right",
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.primary,
  },
  open: { color: colors.wireframe.badgePendingText },
  actionBar: {
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 16,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    ...shadows.actionBar,
  },
  actionButton: { borderRadius: 12 },
});
