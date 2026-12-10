import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import LabeledValue from "@/components/ui/LabeledValue";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import StatTile from "@/components/ui/StatTile";
import StatusBadge from "@/components/ui/StatusBadge";
import Icon from "@/components/ui/Icon";
import {
  JOB_TITLE_ACTIVATION_MESSAGE,
  JOB_TITLE_ALREADY_ACTIVE_DIALOG,
  JOB_TITLE_ALREADY_INACTIVE_DIALOG,
  JOB_TITLE_INACTIVATION_MESSAGE,
  JOB_TITLE_OFFLINE_DIALOG,
  JOB_TITLE_SAVE_FAILED_DIALOG,
  jobTitleActivationConfirmDialog,
  jobTitleForbiddenDialog,
  jobTitleInactivationBlockedDialog,
  jobTitleInactivationConfirmDialog,
} from "@/features/job-titles/job-title-dialogs";
import {
  describeJobTitleInactivationBlock,
  formatJobTitleUpdatedDate,
  getJobTitleStatusPresentation,
} from "@/features/job-titles/job-title-presentation";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import useUserPermissions from "@/hooks/useUserPermissions";
import {
  JOB_TITLE_STATUS,
  activateJobTitle,
  getJobTitle,
  inactivateJobTitle,
} from "@/services/job-titles/job-titles-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants, typography } from "@/theme";

// Texto do estado sem conexão conforme a DEC-031 q3 (mesma resposta da DEC-029 q5).
const OFFLINE_TITLE = "Sem conexão";
const OFFLINE_DESCRIPTION = "Verifique a internet e tente novamente.";

/**
 * Caixa da confirmação de inativação (CARG 03.1). A linha "Nenhum colaborador
 * vinculado" do frame exige uma contagem prévia que o contrato não tem: a
 * caixa sai só com a do histórico, e o ajuste do frame fica com a UX/UI
 * (TASK-UX-015).
 */
function InactivationNote() {
  return (
    <View style={styles.note}>
      <Icon color={colors.palette.green[700]} name="clock" size={16} />
      <Text style={styles.noteText}>Histórico mantido · dá para reativar depois</Text>
    </View>
  );
}

/** Estado da tela para uma falha ao carregar o cargo. */
function loadStateForError(error) {
  if (error?.code === "JOB_TITLE_NOT_FOUND") return "not-found";
  if (error?.code === "FORBIDDEN") return "forbidden";
  if (error?.code === "NETWORK_ERROR" || error?.code === "REQUEST_TIMEOUT") return "offline";
  return "error";
}

/**
 * Detalhe do cargo, inativação (TASK-ORG-013; CARG 03, 03.1 e 03.2) e
 * reativação (TASK-ORG-024; seção 7.6 da especificação de UX/UI).
 *
 * SPEC-007, história 3, conforme o CARG 03: o card do cargo, com "Editar
 * cargo"; o "Resumo do cargo", com a data da última atualização; "Sobre o
 * cargo", com a descrição (FR-013); e o bloco "Inativar cargo" no fim, com o
 * texto da seção 6.2 (DEC-031 q2). As ações exigem `structures.jobTitles.update`;
 * no cargo inativo, o bloco é o de reativação (FR-023; DEC-030 q1).
 *
 * Sem controle otimista (TASK-DOC-042). O código interno não aparece
 * (RN-ORG-88). Ficam de fora "Colaboradores vinculados" (SPEC-011), o
 * "Histórico recente" (SPEC-012; DEC-030 q2), o setor, que o cargo do catálogo
 * não tem (RN-ORG-201), e a exclusão, que a tela não oferece no MVP (FR-019).
 */
export default function JobTitleDetailsScreen() {
  const { id } = useLocalSearchParams();
  const jobTitleId = Array.isArray(id) ? id[0] : id;
  const { user } = useAuth();
  const roles = user?.roles;
  const permissions = useUserPermissions();
  const canUpdate = permissions.includes(PERMISSIONS.JOB_TITLES_UPDATE);
  const [jobTitle, setJobTitle] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [dialog, setDialog] = useState(null);
  const [notice, setNotice] = useState(null);

  const leaveDetails = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/job-titles");
  }, []);

  useHardwareBack(
    useCallback(() => {
      leaveDetails();
      return true;
    }, [leaveDetails]),
  );

  // Recarrega a cada foco: ao voltar da edição, mostra o que foi salvo.
  const loadDetails = useCallback(() => {
    let isMounted = true;

    getJobTitle(jobTitleId, { roles })
      .then((nextJobTitle) => {
        if (!isMounted) return;
        setJobTitle(nextJobTitle);
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted) return;
        setLoadState(loadStateForError(error));
      });

    return () => {
      isMounted = false;
    };
  }, [jobTitleId, roles]);

  useFocusEffect(loadDetails);

  // A confirmação fica com o botão em andamento até a resposta, sem segundo
  // envio (`closeOnPress: false` no `AppModal`; SPEC-007, D12).
  async function confirmInactivation() {
    try {
      const result = await inactivateJobTitle(jobTitleId, { roles });

      setJobTitle(result);
      setDialog(null);
      setNotice("Cargo inativado.");
    } catch (error) {
      // Cada recusa vira o seu pop-up; o `AppModal` fecha o de confirmação.
      switch (error?.code) {
        case "JOB_TITLE_HAS_LINKED_USERS":
          setDialog(
            jobTitleInactivationBlockedDialog(
              describeJobTitleInactivationBlock(error.details, {
                hasParent: Boolean(jobTitle?.parentJobTitleId),
              }),
              {
                onShowUsers: () =>
                  router.push(`/users?jobTitleId=${encodeURIComponent(jobTitleId)}`),
              },
            ),
          );
          return;
        case "JOB_TITLE_ALREADY_INACTIVE": {
          await reloadJobTitle();
          setDialog(JOB_TITLE_ALREADY_INACTIVE_DIALOG);
          return;
        }
        case "FORBIDDEN":
          setDialog(jobTitleForbiddenDialog("inativar"));
          return;
        case "NETWORK_ERROR":
        case "REQUEST_TIMEOUT":
          // O cargo não é mostrado como inativo (D8).
          setDialog(JOB_TITLE_OFFLINE_DIALOG);
          return;
        case "SERVICE_UNAVAILABLE":
          // 503: nada mudou no servidor; recarrega para mostrar a situação atual.
          await reloadJobTitle();
          setDialog(JOB_TITLE_SAVE_FAILED_DIALOG);
          return;
        default:
          setDialog(JOB_TITLE_SAVE_FAILED_DIALOG);
      }
    }
  }

  async function reloadJobTitle() {
    const latest = await getJobTitle(jobTitleId, { roles }).catch(() => null);
    if (latest) setJobTitle(latest);
  }

  // Seção 7.6: sem `If-Match`, porque o cargo não tem controle otimista.
  async function confirmActivation() {
    try {
      const result = await activateJobTitle(jobTitleId, { roles });

      setJobTitle(result);
      setDialog(null);
      setNotice("Cargo reativado.");
    } catch (error) {
      switch (error?.code) {
        case "JOB_TITLE_ALREADY_ACTIVE": {
          const latest = await getJobTitle(jobTitleId, { roles }).catch(() => null);
          if (latest) setJobTitle(latest);
          setDialog(JOB_TITLE_ALREADY_ACTIVE_DIALOG);
          return;
        }
        case "JOB_TITLE_NOT_FOUND":
          setDialog(null);
          setLoadState("not-found");
          return;
        case "FORBIDDEN":
          setDialog(jobTitleForbiddenDialog("reativar"));
          return;
        default:
          setDialog({
            iconName: "error",
            title: "Não foi possível reativar",
            description: "Não foi possível salvar. Tente novamente.",
            primaryAction: { label: "Entendi" },
          });
      }
    }
  }

  // O cargo vem por parâmetro, e não do estado: o React Compiler memoiza esta
  // função lendo as propriedades que ela usa a cada render, e no carregamento o
  // estado ainda é `null`.
  function renderDetails(jobTitle) {
    const status = getJobTitleStatusPresentation(jobTitle.status);
    const isInactive = jobTitle.status === JOB_TITLE_STATUS.INACTIVE;
    const updatedDate = formatJobTitleUpdatedDate(jobTitle.updatedAt);
    const description = jobTitle.description?.trim();

    return (
      <View style={styles.container}>
        {/* CARG 03: sobretítulo, nome, situação e "Editar cargo". */}
        <Card elevated>
          <View style={styles.summary}>
            <Text style={styles.overline}>CARGO</Text>
            <View style={styles.nameRow}>
              <Text accessibilityRole="header" style={styles.name}>
                {jobTitle.name}
              </Text>
              <StatusBadge background={status.background} color={status.color} label={status.label} />
            </View>
            {canUpdate ? (
              <Button
                iconLeft="edit"
                iconSize={18}
                label="Editar cargo"
                onPress={() => router.push(`/job-titles/${jobTitleId}/edit`)}
                size={BUTTON_SIZES.LARGE}
                style={styles.editButton}
                textStyle={styles.editText}
              />
            ) : null}
          </View>
        </Card>

        {/* Os indicadores de colaboradores e de propriedades do frame ficam
            para a SPEC-011 (FR-004 e FR-013). */}
        {updatedDate ? (
          <Card elevated title="Resumo do cargo">
            <View style={styles.tiles}>
              <StatTile label="Atualizado em" style={styles.tile} value={updatedDate} />
            </View>
          </Card>
        ) : null}

        {description ? (
          <Card description="Propósito e principais entregas." elevated title="Sobre o cargo">
            <View style={styles.divider} />
            <LabeledValue label="DESCRIÇÃO" style={styles.descriptionValue} value={description} />
          </Card>
        ) : null}

        {/* Aqui a SPEC-012 encaixa o "Histórico recente" (DEC-030 q2). */}

        {canUpdate && !isInactive ? (
          // CARG 03: bloco vermelho no fim, com o texto da seção 6.2 (DEC-031 q2).
          <View style={[styles.actionBlock, styles.dangerBlock]}>
            <Text accessibilityRole="header" style={[styles.actionTitle, styles.dangerTitle]}>
              Inativar cargo
            </Text>
            <Text style={[styles.actionExplanation, styles.dangerExplanation]}>
              {JOB_TITLE_INACTIVATION_MESSAGE}
            </Text>
            <Button
              accessibilityHint="Pede confirmação antes de inativar"
              accessibilityLabel="Inativar cargo"
              buttonStyle={BUTTON_STYLES.OUTLINE}
              iconColor={colors.palette.red[800]}
              iconLeft="minus-circle"
              iconSize={16}
              label="Inativar"
              onPress={() =>
                setDialog({
                  ...jobTitleInactivationConfirmDialog(confirmInactivation),
                  children: <InactivationNote />,
                })
              }
              size={BUTTON_SIZES.MEDIUM}
              style={[styles.actionButton, styles.inactivateButton]}
              textStyle={[styles.actionText, styles.inactivateText]}
            />
          </View>
        ) : null}

        {canUpdate && isInactive ? (
          // O frame não desenha a reativação: ela ocupa o lugar do bloco de
          // inativação, com o texto da seção 6.4 (FR-023; DEC-030 q1). O ajuste
          // do frame fica com a UX/UI (TASK-UX-015).
          <View style={styles.actionBlock}>
            <Text accessibilityRole="header" style={styles.actionTitle}>
              Reativar cargo
            </Text>
            <Text style={styles.actionExplanation}>{JOB_TITLE_ACTIVATION_MESSAGE}</Text>
            <Button
              accessibilityHint="Pede confirmação antes de reativar"
              accessibilityLabel="Reativar cargo"
              buttonStyle={BUTTON_STYLES.OUTLINE}
              iconLeft="check-circle"
              iconSize={16}
              label="Reativar"
              onPress={() => setDialog(jobTitleActivationConfirmDialog(confirmActivation))}
              size={BUTTON_SIZES.MEDIUM}
              style={styles.actionButton}
              textStyle={styles.actionText}
            />
          </View>
        ) : null}
      </View>
    );
  }

  function renderContent() {
    if (loadState === "loading") {
      return <SkeletonList count={2} label="Carregando" />;
    }

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar à lista", onPress: () => router.replace("/job-titles") }}
          description="Não encontramos este registro. Volte à lista e tente de novo."
          icon="sector"
          title="Cargo não encontrado"
        />
      );
    }

    if (loadState === "forbidden") {
      return (
        <StateCard
          action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
          description="Fale com um administrador para liberar a visualização de cargos."
          icon="lock"
          title="Você não tem acesso a esta área"
        />
      );
    }

    if (loadState === "offline") {
      return (
        <StateCard
          action={{
            label: "Tentar novamente",
            onPress: () => {
              setLoadState("loading");
              loadDetails();
            },
          }}
          description={OFFLINE_DESCRIPTION}
          icon="offline"
          title={OFFLINE_TITLE}
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (loadState === "error") {
      return (
        <StateCard
          action={{
            label: "Tentar novamente",
            onPress: () => {
              setLoadState("loading");
              loadDetails();
            },
          }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar o cargo"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return renderDetails(jobTitle);
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        {/* O subtítulo do frame, "Resumo, equipe e atividade recente.", cita a
            equipe (SPEC-011) e o histórico (SPEC-012), que esta tela não
            mostra: a tela fica sem subtítulo até a UX/UI dar o texto. */}
        <PageHeading
          backAccessibilityLabel="Voltar para cargos"
          onBack={leaveDetails}
          title="Detalhes do cargo"
        />
        {notice ? <InlineNotice message={notice} tone={NOTICE_TONES.SUCCESS} /> : null}
        {renderContent()}
      </ScrollView>

      <AppModal
        {...(dialog ?? {})}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      />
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
  container: { gap: 16 },
  summary: { gap: 12 },
  overline: {
    ...fontVariants.inter.semiBold,
    fontSize: 12,
    letterSpacing: 1,
    color: colors.brand.primary,
  },
  nameRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  name: {
    ...typography.h4,
    ...fontVariants.inter.bold,
    flex: 1,
    color: colors.palette.grey[900],
  },
  editButton: { width: "100%", borderRadius: 12 },
  editText: { ...fontVariants.inter.semiBold, fontSize: 16 },
  tiles: { flexDirection: "row", gap: 8 },
  tile: { flex: 1, maxWidth: "33%" },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  descriptionValue: { paddingVertical: 0 },
  actionBlock: {
    padding: 16,
    gap: 8,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  dangerBlock: {
    borderColor: colors.palette.red[600],
    backgroundColor: colors.palette.red[50],
  },
  actionTitle: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  dangerTitle: { color: colors.palette.red[800] },
  actionExplanation: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[700],
  },
  dangerExplanation: { color: colors.palette.red[800] },
  actionButton: {
    alignSelf: "flex-start",
    minHeight: 44,
    marginTop: 4,
    borderRadius: 8,
    paddingHorizontal: 16,
  },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  inactivateButton: { borderColor: colors.palette.red[800], backgroundColor: colors.surface.default },
  inactivateText: { color: colors.palette.red[800] },
  note: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    padding: 12,
    borderRadius: 8,
    backgroundColor: colors.palette.red[50],
  },
  noteText: {
    ...typography.body,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.palette.grey[900],
  },
});
