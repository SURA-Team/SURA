import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import Toast from "@/components/ui/Toast";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_APPEARANCES, STATE_CARD_TONES } from "@/components/ui/StateCard";
import StatusBadge from "@/components/ui/StatusBadge";
import ImpactSections from "@/components/ui/ImpactSections";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import { cancelledInvitationsNotice, toCount } from "@/features/impact/impact-messages";
import JobTitleOfflineBanner, {
  JOB_TITLE_OFFLINE_MESSAGES,
} from "@/features/job-titles/components/JobTitleOfflineBanner";
import RecentHistory from "@/features/history/components/RecentHistory";
import { HISTORY_SUBJECTS } from "@/features/history/history-presentation";
import useRecentHistory from "@/features/history/use-recent-history";
import JobTitleLinkedUsers from "@/features/job-titles/components/JobTitleLinkedUsers";
import JobTitleNumbers from "@/features/job-titles/components/JobTitleNumbers";
import JobTitleRolesCard from "@/features/job-titles/components/JobTitleRolesCard";
import {
  JOB_TITLE_ALREADY_ACTIVE_DIALOG,
  JOB_TITLE_DIALOG_LOOKS,
  JOB_TITLE_INACTIVATION_MESSAGE,
  jobTitleActivationConfirmDialog,
  jobTitleAlreadyInactiveDialog,
  jobTitleForbiddenDialog,
  jobTitleInactivationBlockedDialog,
  jobTitleInactivationConfirmDialog,
  jobTitleInactivationUnavailableDialog,
} from "@/features/job-titles/job-title-dialogs";
import {
  formatJobTitleUpdatedDate,
  getJobTitleStatusPresentation,
} from "@/features/job-titles/job-title-presentation";
import { jobTitleTagStyles } from "@/features/job-titles/job-title-tag-styles";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import {
  JOB_TITLE_STATUS,
  activateJobTitle,
  getJobTitle,
  getJobTitleInactivationImpact,
  inactivateJobTitle,
} from "@/services/job-titles/job-titles-service";
import { listJobTitleHistory } from "@/services/history/history-service";
import { getJobTitleRoles } from "@/services/job-title-roles/job-title-roles-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants, typography } from "@/theme";

// Sem descrição, "Sobre o cargo" continua, com este texto (CARG 07.28; D11).
const WITHOUT_DESCRIPTION = "Nenhuma descrição informada.";
// Texto do card "Reativar cargo" do CARG 07.29 e 07.38. A confirmação usa o da
// seção 6.4 das Mensagens.
const ACTIVATION_CARD_TEXT = "O cargo volta a aparecer nos setores e nos convites.";

/** Falha de rede ou tempo esgotado (SPEC-007, D8). */
function isOfflineError(error) {
  return error?.code === "NETWORK_ERROR" || error?.code === "REQUEST_TIMEOUT";
}

/**
 * Estado da tela para uma falha ao carregar o cargo. Sem o cargo na tela, a
 * falha de rede é erro de carregamento (CARG 07.33; D8).
 */
function loadStateForError(error) {
  if (error?.code === "JOB_TITLE_NOT_FOUND") return "not-found";
  if (error?.code === "FORBIDDEN") return "forbidden";
  return "error";
}

/**
 * Card de perfis a partir do resultado de `getJobTitleRoles` (D15): `null`
 * esconde o card (sem `users.roles.read` ou `FORBIDDEN`); a falha mostra
 * "Perfis indisponíveis no momento.".
 */
function rolesCardOf(result) {
  if (result.status === "fulfilled") {
    // `null`: sem `users.roles.read`, a consulta nem foi feita.
    return result.value ? { roles: result.value.roles, unavailable: false } : null;
  }
  if (result.reason?.code === "FORBIDDEN") return null;
  return { roles: [], unavailable: true };
}

/**
 * Detalhe do cargo, inativação (TASK-ORG-013; CARG 03, 03.1 e 03.2) e
 * reativação (TASK-ORG-024; seção 7.6 da especificação de UX/UI).
 *
 * SPEC-007, história 3, conforme o CARG 07.27 (D11): o topo com nome, situação
 * e "Atualizado em"; "Sobre o cargo", sempre, com "Nenhuma descrição
 * informada." sem descrição (CARG 07.28); o card "Perfis do cargo", só com
 * `users.roles.read` (D15; DEC-055 q1); o card "Ações do cargo", só com
 * `structures.jobTitles.update`, com "Inativar cargo" no cargo ativo e só
 * "Reativar cargo" no inativo (FR-023); e **Editar cargo** na barra fixa, só no
 * cargo ativo (DOC-070 q5).
 *
 * `getJobTitle` e `getJobTitleRoles` saem juntas, e a tela aparece quando as
 * duas terminam; a falha dos perfis fica no card (D15). Na recarga por foco,
 * com o cargo na tela, a falha de rede mantém os dados e mostra a faixa de sem
 * conexão (CARG 07.34; D8).
 *
 * Sem controle otimista (TASK-DOC-042). O código interno não aparece
 * (RN-ORG-88). Os números de colaboradores e de propriedades e "Colaboradores
 * vinculados" vêm em `getJobTitle` (SPEC-011; CARG 11.03 e 11.04). Ficam de
 * fora o "Histórico recente" (SPEC-012; DEC-030 q2), o setor, que o cargo do catálogo
 * não tem (RN-ORG-201), e a exclusão, que a tela não oferece no MVP (FR-019).
 */
export default function JobTitleDetailsScreen() {
  const { id } = useLocalSearchParams();
  const jobTitleId = Array.isArray(id) ? id[0] : id;
  const { user } = useAuth();
  const roles = user?.roles;
  // As permissões decidem se os perfis são pedidos: a primeira carga espera
  // por elas, para o cargo não ser pedido duas vezes (D15).
  const { permissions, can, isLoaded: permissionsLoaded } = useUserPermissionsState();
  const canUpdate = permissions.includes(PERMISSIONS.JOB_TITLES_UPDATE);
  const canReadRoles = permissions.includes(PERMISSIONS.ROLES_READ);
  const canUpdateRoles = permissions.includes(PERMISSIONS.JOB_TITLE_ROLES_UPDATE);
  // O cargo vale para todas as propriedades: a permissão com escopo não basta
  // (SPEC-012, pesquisa D12). Sem ela, o bloco não aparece (HIST 12.07).
  const canReadHistory = can(PERMISSIONS.HISTORY_READ, {});
  const listHistory = useCallback(
    (query) => listJobTitleHistory(jobTitleId, query, { roles }),
    [jobTitleId, roles],
  );
  const recentHistory = useRecentHistory(listHistory, canReadHistory);
  const [jobTitle, setJobTitle] = useState(null);
  const [rolesCard, setRolesCard] = useState(null);
  const [isOffline, setIsOffline] = useState(false);
  // A falha de rede na inativação também mostra a faixa, mas a ação dela reabre
  // a confirmação, em vez de recarregar (CARG 07.42; D8).
  const [isInactivationOffline, setIsInactivationOffline] = useState(false);
  const [loadState, setLoadState] = useState("loading");
  // O cargo da última carga que deu certo, lido na falha de rede (D8).
  const jobTitleRef = useRef(jobTitle);
  const scrollRef = useRef(null);
  useEffect(() => {
    jobTitleRef.current = jobTitle;
  }, [jobTitle]);
  const [dialog, setDialog] = useState(null);
  const [checkingInactivation, setCheckingInactivation] = useState(false);
  const [notice, setNotice] = useState(null);
  // CARG 07.38: "Cargo inativado." num aviso escuro no rodapé (toast).
  const [toast, setToast] = useState(null);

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

  // Recarrega a cada foco: ao voltar da edição ou de Vínculos → Cargos, mostra
  // o que foi salvo. Os perfis só são pedidos com `users.roles.read` (D15).
  const loadDetails = useCallback(() => {
    if (!permissionsLoaded) return undefined;

    let isMounted = true;

    Promise.allSettled([
      getJobTitle(jobTitleId, { roles }),
      canReadRoles ? getJobTitleRoles(jobTitleId, { roles }) : Promise.resolve(null),
    ]).then(([jobTitleResult, rolesResult]) => {
      if (!isMounted) return;

      if (jobTitleResult.status === "rejected") {
        const error = jobTitleResult.reason;
        // CARG 07.34: com o cargo na tela, os dados ficam, com a faixa.
        if (isOfflineError(error) && jobTitleRef.current) {
          setIsOffline(true);
          setLoadState("ready");
          return;
        }
        setLoadState(loadStateForError(error));
        return;
      }

      setJobTitle(jobTitleResult.value);
      setRolesCard(rolesCardOf(rolesResult));
      setIsOffline(false);
      setLoadState("ready");
    });

    return () => {
      isMounted = false;
    };
  }, [canReadRoles, jobTitleId, permissionsLoaded, roles]);

  useFocusEffect(loadDetails);

  // Consulta prévia ao tocar em inativar (SPEC-010, D16): bloqueado, abre o
  // CARG 10.03 sem a confirmação; livre, o CARG 10.01 ou 10.02 com os convites
  // a cancelar e os cargos abaixo que sobem. Falha da consulta: CARG 10.05, e
  // "Tentar novamente" repete a consulta (DEC-083 q1).
  async function openInactivationConfirm() {
    setIsInactivationOffline(false);
    setCheckingInactivation(true);

    try {
      const impact = await getJobTitleInactivationImpact(jobTitleId, { roles });

      if (impact.blocked) {
        setDialog(
          jobTitleInactivationBlockedDialog(impact.details, {
            onShowUsers: () =>
              router.push(`/users?jobTitleId=${encodeURIComponent(jobTitleId)}`),
          }),
        );
        return;
      }

      const subordinatesCount = toCount(impact.details?.effects?.subordinatesCount);
      const parentId = jobTitle?.parentJobTitleId;
      const parentName =
        subordinatesCount > 0 && parentId
          ? (await getJobTitle(parentId, { roles }).catch(() => null))?.name ?? null
          : null;

      setDialog(
        jobTitleInactivationConfirmDialog(confirmInactivation, {
          pendingInvitationsCount: toCount(impact.details?.effects?.pendingInvitationsCount),
          subordinatesCount,
          parentName,
        }),
      );
    } catch (error) {
      switch (error?.code) {
        case "JOB_TITLE_ALREADY_INACTIVE":
          setDialog(jobTitleAlreadyInactiveDialog({ onShowCurrent: loadDetails }));
          return;
        case "FORBIDDEN":
          setDialog(jobTitleForbiddenDialog("editar ou inativar"));
          return;
        case "NETWORK_ERROR":
        case "REQUEST_TIMEOUT":
          setDialog(null);
          setIsInactivationOffline(true);
          scrollRef.current?.scrollTo?.({ y: 0, animated: true });
          return;
        default:
          setDialog(jobTitleInactivationUnavailableDialog(openInactivationAgain));
      }
    } finally {
      setCheckingInactivation(false);
    }
  }

  // "Tentar novamente" da consulta prévia: fecha o aviso e consulta de novo.
  function openInactivationAgain() {
    setDialog(null);
    return openInactivationConfirm();
  }

  // A confirmação fica com "Inativando…" até a resposta, sem segundo envio
  // (`closeOnPress: false` e `loadingLabel` no `AppModal`; SPEC-007, D12).
  async function confirmInactivation() {
    try {
      const result = await inactivateJobTitle(jobTitleId, { roles });

      setJobTitle((current) => ({ ...current, ...result }));
      setDialog(null);
      setNotice(null);
      // CARG 10.04: o aviso traz os convites cancelados, quando houve.
      setToast(
        cancelledInvitationsNotice("Cargo inativado.", result.effects?.cancelledInvitationsCount) ??
          "Cargo inativado.",
      );
    } catch (error) {
      // Cada recusa vira o seu pop-up; o `AppModal` fecha o de confirmação.
      switch (error?.code) {
        // Ocupante entrou entre a consulta e a confirmação: o bloqueio.
        case "JOB_TITLE_HAS_LINKED_USERS":
          setDialog(
            jobTitleInactivationBlockedDialog(error.details, {
              onShowUsers: () =>
                router.push(`/users?jobTitleId=${encodeURIComponent(jobTitleId)}`),
            }),
          );
          return;
        case "JOB_TITLE_ALREADY_INACTIVE":
          // CARG 07.41: a recarga fica para o toque em Ver situação atual.
          setDialog(jobTitleAlreadyInactiveDialog({ onShowCurrent: loadDetails }));
          return;
        case "FORBIDDEN":
          // CARG 07.35: texto da seção 3.1 das Mensagens (D11).
          setDialog(jobTitleForbiddenDialog("editar ou inativar"));
          return;
        case "NETWORK_ERROR":
        case "REQUEST_TIMEOUT":
          // CARG 07.42: a confirmação fecha, e a faixa aparece; o cargo não é
          // mostrado como inativo (D8).
          setDialog(null);
          setIsInactivationOffline(true);
          // A faixa fica no topo: a tela sobe até ela (CARG 07.42).
          scrollRef.current?.scrollTo?.({ y: 0, animated: true });
          return;
        default:
          // 503 e falha genérica (CARG 10.05): nada mudou no servidor;
          // "Tentar novamente" repete a ação.
          await reloadJobTitle();
          setDialog(jobTitleInactivationUnavailableDialog(confirmInactivation));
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

      setJobTitle((current) => ({ ...current, ...result }));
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
            ...JOB_TITLE_DIALOG_LOOKS.error,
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
        {/* CARG 07.27: topo com nome, situação e a data da última atualização. */}
        <Card variant={CARD_VARIANTS.FRAME}>
          <View style={styles.summary}>
            <View style={styles.nameRow}>
              {/* Uma linha, com reticências, como no frame. */}
              <Text accessibilityRole="header" numberOfLines={1} style={styles.name}>
                {jobTitle.name}
              </Text>
              <StatusBadge
                background={status.background}
                color={status.color}
                label={status.label}
                style={jobTitleTagStyles.badge}
                textStyle={jobTitleTagStyles.badgeText}
              />
            </View>
            {updatedDate ? (
              <Text style={styles.updatedAt}>{`Atualizado em ${updatedDate}`}</Text>
            ) : null}
          </View>
        </Card>

        {/* CARG 11.03: os números e as pessoas logo abaixo do topo. */}
        {jobTitle.collaboratorsCount !== undefined || jobTitle.propertiesCount !== undefined ? (
          <Card variant={CARD_VARIANTS.FRAME}>
            <JobTitleNumbers
              numbers={[
                { label: "Colaboradores", value: jobTitle.collaboratorsCount },
                { label: "Propriedades", value: jobTitle.propertiesCount },
              ]}
            />
          </Card>
        ) : null}
        <JobTitleLinkedUsers
          linkedUsers={jobTitle.linkedUsers}
          onRetry={loadDetails}
          onShowAll={() => router.push(`/users?jobTitleId=${encodeURIComponent(jobTitleId)}`)}
        />

        {/* "Sobre o cargo" sempre aparece (CARG 07.27 e 07.28; D11). */}
        <Card title="Sobre o cargo" variant={CARD_VARIANTS.FRAME}>
          <Text style={description ? styles.description : styles.emptyDescription}>
            {description || WITHOUT_DESCRIPTION}
          </Text>
        </Card>

        {rolesCard ? (
          <JobTitleRolesCard
            onCompleteInLinks={
              // DEC-056 q1: o conserto do cargo sem perfil, só para quem edita
              // perfis. No cargo inativo, os perfis não podem ser gravados
              // (`replaceJobTitleRoles` exige cargo ativo): sem o botão.
              canUpdateRoles && !isInactive
                ? () => router.push(`/links/job-titles/${jobTitleId}`)
                : undefined
            }
            roles={rolesCard.roles}
            unavailable={rolesCard.unavailable}
          />
        ) : null}

        {/* Aqui a SPEC-012 encaixa o "Histórico recente" (DEC-030 q2). */}

        {/* CARG 07.27 e 07.29: um card próprio, "Inativar cargo" ou "Reativar
            cargo", com o botão na largura toda. */}
        {canUpdate ? (isInactive ? renderActivationAction() : renderInactivationAction()) : null}
      </View>
    );
  }

  // CARG 07.27: "Inativar cargo" com a explicação do efeito da seção 6.2
  // (DEC-031 q2), e não o texto do frame.
  function renderInactivationAction() {
    return (
      <Card title="Inativar cargo" variant={CARD_VARIANTS.FRAME}>
        <Text style={styles.actionExplanation}>{JOB_TITLE_INACTIVATION_MESSAGE}</Text>
        <Button
          accessibilityHint="Pede confirmação antes de inativar"
          accessibilityLabel="Inativar cargo"
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label="Inativar"
          onPress={openInactivationConfirm}
          size={BUTTON_SIZES.LARGE}
          style={[styles.actionButton, styles.inactivateButton]}
          textStyle={[styles.actionText, styles.inactivateText]}
        />
      </Card>
    );
  }

  // CARG 07.29: no cargo inativo, só "Reativar cargo" (FR-023; DOC-070 q5), com
  // o texto do frame.
  function renderActivationAction() {
    return (
      <Card title="Reativar cargo" variant={CARD_VARIANTS.FRAME}>
        <Text style={styles.actionExplanation}>{ACTIVATION_CARD_TEXT}</Text>
        <Button
          accessibilityHint="Pede confirmação antes de reativar"
          accessibilityLabel="Reativar cargo"
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label="Reativar"
          onPress={() => setDialog(jobTitleActivationConfirmDialog(confirmActivation))}
          size={BUTTON_SIZES.LARGE}
          style={[styles.actionButton, styles.activateButton]}
          textStyle={styles.actionText}
        />
      </Card>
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
          appearance={STATE_CARD_APPEARANCES.FRAME}
          description="Não encontramos este registro. Volte à lista e tente de novo."
          icon="search"
          title="Cargo não encontrado"
          tone={STATE_CARD_TONES.NEUTRAL}
        />
      );
    }

    if (loadState === "forbidden") {
      return (
        <StateCard
          action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
          appearance={STATE_CARD_APPEARANCES.FRAME}
          description="Fale com um administrador para liberar a visualização de cargos."
          icon="lock"
          title="Você não tem acesso a esta área"
          tone={STATE_CARD_TONES.NEUTRAL}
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
          appearance={STATE_CARD_APPEARANCES.FRAME}
          description="Verifique sua conexão e tente novamente."
          icon="alert-triangle"
          title="Não foi possível carregar o cargo"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return renderDetails(jobTitle);
  }

  // `sections` é o conteúdo dos CARG 10.01 a 10.03; o resto vai para o `AppModal`.
  const { sections, ...dialogProps } = dialog ?? {};

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        ref={scrollRef}
        showsVerticalScrollIndicator={false}
      >
        {/* Sem subtítulo, como no CARG 11.03. */}
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar para cargos"
          backIconColor={colors.brand.deep}
          onBack={leaveDetails}
          title="Detalhes do cargo"
        />
        {isInactivationOffline ? (
          <JobTitleOfflineBanner
            message={JOB_TITLE_OFFLINE_MESSAGES.inactivation}
            onRetry={openInactivationConfirm}
          />
        ) : isOffline ? (
          <JobTitleOfflineBanner message={JOB_TITLE_OFFLINE_MESSAGES.detail} onRetry={loadDetails} />
        ) : null}
        {notice ? <InlineNotice message={notice} tone={NOTICE_TONES.SUCCESS} /> : null}
        {renderContent()}
        {loadState === "ready" && canReadHistory ? (
          <RecentHistory
            entries={recentHistory.entries}
            isLoading={recentHistory.isLoading}
            onRetry={recentHistory.retry}
            onShowAll={() =>
              router.push({
                pathname: "/job-titles/[id]/history",
                params: { id: jobTitleId, name: jobTitle?.name },
              })
            }
            subject={HISTORY_SUBJECTS.JOB_TITLE}
          />
        ) : null}
      </ScrollView>

      {/* CARG 07.27: Editar cargo na barra fixa, só no cargo ativo e com a
          permissão (D11; DOC-070 q5). */}
      {loadState === "ready" && jobTitle && canUpdate && jobTitle.status !== JOB_TITLE_STATUS.INACTIVE ? (
        <View style={styles.actionBar}>
          <Button
            label="Editar cargo"
            onPress={() => router.push(`/job-titles/${jobTitleId}/edit`)}
            size={BUTTON_SIZES.LARGE}
            style={styles.editButton}
            textStyle={styles.editText}
          />
        </View>
      ) : null}

      <Toast message={toast} onHide={() => setToast(null)} />

      <AppModal
        {...dialogProps}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      >
        {sections ? <ImpactSections sections={sections} /> : null}
      </AppModal>
      <LoadingOverlay accessibilityLabel="Verificando a inativação" visible={checkingInactivation} />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  // CARG 07.27: 11 acima do "Voltar", que tem a própria linha de 44.
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 11,
    gap: 16,
  },
  container: { gap: 16 },
  summary: { gap: 8 },
  nameRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  // O nome ocupa a linha e empurra o selo para a direita (CARG 07.27).
  name: {
    ...fontVariants.inter.bold,
    flex: 1,
    fontSize: 20,
    lineHeight: 29,
    color: colors.palette.grey[900],
  },
  editButton: { width: "100%", maxWidth: 720, alignSelf: "center", borderRadius: 12 },
  editText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  // Texto de apoio em cinza: data, descrição vazia e explicação das ações.
  updatedAt: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  description: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[900],
  },
  emptyDescription: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    // CARG 07.27: sombra 0 -2 8 de 6% para cima.
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
  },
  actionExplanation: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  // CARG 07.27 e 07.29: contorno de 2, raio 12, sem fundo; "Inativar" em
  // vermelho #A9302D.
  actionButton: {
    alignSelf: "stretch",
    borderRadius: 12,
    borderWidth: 2,
    backgroundColor: "transparent",
  },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  inactivateButton: { borderColor: colors.palette.red[700] },
  inactivateText: { color: colors.palette.red[700] },
  activateButton: { borderColor: colors.brand.primary },
});
