import { router } from "expo-router";
import { useCallback } from "react";
import { FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import { TaskFailureNotice, TaskLoadingCaption } from "@/features/tasks/components/TaskGroupList";
import TaskNote from "@/features/tasks/components/TaskNote";
import TaskStateCard from "@/features/tasks/components/TaskStateCard";
import TeamAccessDenied, { isAccessFailure } from "@/features/tasks/components/TeamAccessDenied";
import TeamFilter from "@/features/tasks/components/TeamFilter";
import TeamIndicators from "@/features/tasks/components/TeamIndicators";
import TeamMemberRow from "@/features/tasks/components/TeamMemberRow";
import {
  TeamIndicatorsSkeleton,
  TeamMembersSkeleton,
} from "@/features/tasks/components/TeamPanelSkeleton";
import { taskOfflineBannerStyles } from "@/features/tasks/task-offline-banner-styles";
import {
  canFilter,
  filterParamsOf,
  hasFilter,
  isTeamIdle,
  NO_FILTER,
  subtitleOf,
  TEAM_FAILURE,
  teamOfflineMessageOf,
  updatedLabelOf,
} from "@/features/tasks/team/team-panel-model";
import useTeamPanel from "@/features/tasks/team/useTeamPanel";
import useConnection from "@/features/tasks/useConnection";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants } from "@/theme";

// Textos dos frames TAR 38.01 a 38.10. Os marcados com PENDENTE não estão nos frames e
// ficam para a UX/UI confirmar.
const TEXTS = Object.freeze({
  title: "Painel da equipe",
  members: "Pessoas da equipe",
  membersCount: (count) => `Pessoas da equipe · ${count}`,
  clearFilters: "Limpar filtros",
  loading: "Carregando o painel…",
  idle: "Sua equipe ainda não tem tarefas. O percentual aparece quando houver tarefas concluídas com prazo.",
  footnote: "Os números contam só as tarefas passadas para a equipe. Lembretes pessoais não entram.",
  errorTitle: "Não foi possível carregar o painel",
  errorDescription: "Confira sua internet e tente novamente.",
  retry: "Tentar novamente",
  // PENDENTE (UX/UI): a falha ao atualizar, com o painel já na tela, e a equipe sem
  // nenhuma pessoa não estão nos frames.
  reloadError: "Não foi possível atualizar o painel.",
  emptyTitle: "Ninguém na equipe por enquanto",
  emptyDescription: "Quando houver pessoas ativas na equipe, elas aparecem aqui.",
});

/**
 * Painel da equipe (SPEC-038, histórias 1 e 4; frames TAR 38.01 a 38.10): os quatro
 * indicadores das tarefas da equipe e as pessoas, pelo nome e sem ranking (FR-005), com
 * as abertas e as atrasadas de cada uma. O toque na pessoa abre as tarefas dela.
 *
 * Quem é gestor e quem é da equipe são do servidor: quem não é gestor de ninguém recebe
 * 403 e vê o aviso do TAR 38.06. O filtro só aparece para quem tem mais de uma unidade.
 * Sem conexão, o que já carregou continua na tela, com a hora dos dados.
 *
 * A entrada no menu (TAR 38.07) fica abaixo de Minhas tarefas, só para quem é gestor
 * (`useTeamAccess`, no `AppHeader`).
 */
export default function TeamPanelScreen() {
  const permissions = usePermissionsState();
  const context = useServiceContext();
  const { online, markOffline } = useConnection();
  const leave = useBackTo("/home");
  const isPermissionsReady = !permissions.isLoading && !permissions.hasError;
  const canRead = permissions.can(PERMISSIONS.TASKS_READ);

  const handleFailure = useCallback(
    (failure) => {
      if (failure === TEAM_FAILURE.OFFLINE) markOffline();
    },
    [markOffline],
  );
  const { panel, filter, requestedFilter, failure, isFiltering, reload, applyFilter } =
    useTeamPanel({ context, enabled: isPermissionsReady && canRead, onFailure: handleFailure });

  if ((isPermissionsReady && !canRead) || isAccessFailure(failure)) {
    return <TeamAccessDenied failure={failure ?? TEAM_FAILURE.FORBIDDEN} onBack={leave} />;
  }

  const isOffline = !online;
  const hasError = permissions.hasError || (failure !== null && panel === null);
  const isLoading = !hasError && (panel === null || isFiltering);
  const hasPanel = !hasError && !isLoading;
  const members = hasPanel ? panel.members : [];

  function openMember(member) {
    // A unidade do filtro vai junto: fora dela, a pessoa pode estar além das 200 do painel
    // sem filtro (plan.md, D9).
    const query = new URLSearchParams(filterParamsOf(filter)).toString();
    router.push(`/tasks/team/${encodeURIComponent(member.id)}${query ? `?${query}` : ""}`);
  }

  function renderNotice() {
    if (isOffline) {
      return (
        <OfflineBanner
          icon="wifi-off"
          iconSize={20}
          message={teamOfflineMessageOf(panel.generatedAt)}
          style={taskOfflineBannerStyles.banner}
          textStyle={taskOfflineBannerStyles.text}
        />
      );
    }
    if (failure) return <TaskFailureNotice message={TEXTS.reloadError} onRetry={reload} />;
    if (isTeamIdle(panel)) return <TaskNote icon="info" isInfo message={TEXTS.idle} />;

    return null;
  }

  function renderBody() {
    if (hasError) {
      return (
        <TaskStateCard
          action={{
            label: TEXTS.retry,
            onPress: permissions.hasError ? permissions.reload : reload,
          }}
          description={TEXTS.errorDescription}
          icon="alert-triangle"
          title={TEXTS.errorTitle}
          tone={STATE_CARD_TONES.ATTENTION}
        />
      );
    }
    if (isLoading) {
      return (
        <>
          <TeamIndicatorsSkeleton />
          <Text style={styles.listTitle}>{TEXTS.members}</Text>
          <TeamMembersSkeleton />
          <TaskLoadingCaption label={TEXTS.loading} />
        </>
      );
    }

    return (
      <>
        {renderNotice()}
        <TeamIndicators indicators={panel.indicators} />
        <View style={styles.listHeading}>
          <Text accessibilityRole="header" style={styles.listTitle}>
            {TEXTS.membersCount(members.length)}
          </Text>
          {hasFilter(filter) ? (
            <Pressable
              accessibilityRole="button"
              accessibilityState={{ disabled: isOffline }}
              disabled={isOffline}
              // Com os 20 do texto, o toque tem 44.
              hitSlop={12}
              onPress={() => applyFilter(NO_FILTER)}
              style={({ pressed }) => [isOffline && styles.disabled, pressed && styles.pressed]}
            >
              <Text style={styles.clearFilters}>{TEXTS.clearFilters}</Text>
            </Pressable>
          ) : (
            <Text style={styles.updated}>{updatedLabelOf(panel.generatedAt)}</Text>
          )}
        </View>
        {members.length === 0 ? (
          <TaskStateCard
            description={TEXTS.emptyDescription}
            icon="users"
            title={TEXTS.emptyTitle}
            tone={STATE_CARD_TONES.TASK_NEUTRAL}
          />
        ) : null}
      </>
    );
  }

  // Só o painel de uma equipe, com tarefas e conectado, tem a nota (TAR 38.01).
  const hasFootnote =
    hasPanel &&
    !isOffline &&
    !canFilter(panel.units) &&
    members.length > 0 &&
    !isTeamIdle(panel);

  return (
    <View style={styles.screen}>
      <FlatList
        contentContainerStyle={styles.content}
        data={members}
        keyExtractor={(member) => member.id}
        ListFooterComponent={
          hasFootnote ? <Text style={styles.footnote}>{TEXTS.footnote}</Text> : null
        }
        ListHeaderComponent={
          <View style={[styles.header, members.length > 0 && styles.headerWithList]}>
            <View style={styles.heading}>
              <Text accessibilityRole="header" style={styles.title}>
                {TEXTS.title}
              </Text>
              {/* No erro, sem os dados da equipe, a linha não aparece; ao carregar, o
                  espaço dela fica, para a tela não pular (PENDENTE, UX/UI). */}
              {hasError ? null : (
                <Text style={styles.subtitle}>{hasPanel ? subtitleOf(panel, filter) : " "}</Text>
              )}
            </View>
            {panel && canFilter(panel.units) && !hasError ? (
              <TeamFilter
                disabled={isOffline}
                filter={isFiltering ? requestedFilter : filter}
                onApply={applyFilter}
                units={panel.units}
              />
            ) : null}
            {renderBody()}
          </View>
        }
        renderItem={({ item, index }) => (
          <TeamMemberRow
            isFirst={index === 0}
            isLast={index === members.length - 1}
            member={item}
            onPress={openMember}
          />
        )}
        showsVerticalScrollIndicator={false}
      />
    </View>
  );
}

const GAP = 16;

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingVertical: 24,
  },
  header: { gap: GAP },
  headerWithList: { marginBottom: GAP },
  heading: { gap: 4 },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
  },
  subtitle: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  listHeading: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  listTitle: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  updated: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  clearFilters: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  footnote: {
    ...fontVariants.inter.regular,
    marginTop: GAP,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  disabled: { opacity: 0.5 },
  pressed: { opacity: 0.72 },
});
