import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useMemo, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import {
  Caption,
  FloatingNotice,
  InfoNote,
  ListCard,
  OptionRow,
  SectionLabel,
} from "@/features/chat/components/ChatParts";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import MuteDurationSheet from "@/features/chat/components/MuteDurationSheet";
import ParticipantRow from "@/features/chat/components/ParticipantRow";
import {
  CONVERSATION_KIND,
  counterpartNameOf,
  describeConversation,
  DETAIL_SEPARATOR,
  formatCount,
  LOAD_FAILURE,
  loadFailureOf,
  participantsLabelOf,
} from "@/features/chat/conversation-presentation";
import {
  canRemoveParticipant,
  canTogglePublication,
  conversationNounOf,
  GROUP_FAILURE,
  groupActionsOf,
  groupFailureOf,
  mustChooseSuccessor,
  offlineNoticeOf,
  publicationLabelOf,
} from "@/features/chat/group-model";
import { isFormerParticipant } from "@/features/chat/history-access";
import { muteSuccessOf, UNMUTE_SUCCESS } from "@/features/chat/mute-presentation";
import { searchRouteOf } from "@/features/chat/search-model";
import useConversationMute from "@/features/chat/useConversationMute";
import useParticipantPages from "@/features/chat/useParticipantPages";
import usePresence from "@/features/chat/usePresence";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import {
  getConversation,
  leaveConversation,
  removeConversationParticipant,
  updateConversationParticipant,
} from "@/services/chat/chat-service";
import { colors, fontVariants, typography } from "@/theme";

// SPEC-027 (T037; CHAT 27.05): canais não assinam nem mostram presença (FR-005b).
export const CHANNEL_PRESENCE_CAPTION =
  "Canais não mostram quem está online, porque podem ter centenas de pessoas.";

const AUTOMATIC_KINDS = new Set([CONVERSATION_KIND.GENERAL_CHANNEL, CONVERSATION_KIND.PROPERTY_CHANNEL]);

/** "12/11/2026": a data de criação no resumo (CHAT 22.11). */
function formatCreatedAt(isoDate) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  return new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric" }).format(date);
}

/**
 * Linha abaixo do nome no resumo: "Grupo · 5 participantes · criado em
 * 12/11/2026" (CHAT 22.11), "Canal · 8 participantes · você gerencia" (CHAT
 * 22.13) ou "Canal automático · todos os colaboradores ativos" (CHAT 22.14).
 */
function summaryLineOf(conversation, presentation) {
  if (presentation.kind === CONVERSATION_KIND.GENERAL_CHANNEL) {
    return ["Canal automático", "todos os colaboradores ativos"].join(DETAIL_SEPARATOR);
  }
  if (presentation.kind === CONVERSATION_KIND.PROPERTY_CHANNEL) {
    return ["Canal automático", "colaboradores lotados na propriedade"].join(DETAIL_SEPARATOR);
  }

  const created = conversation.createdAt ? formatCreatedAt(conversation.createdAt) : "";
  const parts = [presentation.badge, participantsLabelOf(conversation)];

  if (presentation.kind === CONVERSATION_KIND.MANUAL_CHANNEL && conversation.viewer?.canManageParticipants) {
    parts.push("você gerencia");
  } else if (created) {
    parts.push(`criado em ${created}`);
  }

  return parts.filter(Boolean).join(DETAIL_SEPARATOR);
}

/** Ação redonda do resumo, com o nome embaixo (CHAT 22.11). */
function QuickAction({ icon, label, hint, disabled = false, onPress }) {
  return (
    <Pressable
      accessibilityHint={hint}
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [styles.quickAction, pressed && styles.pressed]}
    >
      <View style={styles.quickIcon}>
        <Icon color={colors.brand.primary} name={icon} size={20} />
      </View>
      <Text style={styles.quickLabel}>{label}</Text>
    </Pressable>
  );
}

/**
 * Detalhe do grupo ou canal (SPEC-022, histórias 2 a 4; CHAT 22.11 a 22.16,
 * 22.24 e 22.26): o resumo e as ações que `viewer` permite.
 *
 * - Grupo e canal manual: participantes, com o dono primeiro. "Adicionar" e
 *   "Remover" só com `viewer.canManageParticipants` (cenário 3.4); remover pede
 *   confirmação (CHAT 22.15).
 * - No canal manual, cada participante aparece como "Publica" ou "Só lê", e
 *   quem gerencia (o dono ou `chat.channels.manage`) toca no participante para
 *   liberar ou retirar a publicação, com confirmação (cenário 4.3, CHAT 22.13 e
 *   22.24).
 * - Canal geral e canal da propriedade: a quantidade de participantes, sem a
 *   lista, e o aviso de que o canal acompanha a lotação, sem a opção de sair
 *   (cenário 4.5, CHAT 22.14).
 * - "Sair" só com `viewer.canLeave`. Sair pede confirmação (CHAT 22.16 e
 *   22.26); o dono com outros participantes escolhe antes o novo dono
 *   (cenários 3.6 e 4.6, CHAT 22.17 e 22.27).
 *
 * As regras ficam no servidor (princípio VIII): uma recusa vira aviso, e a tela
 * recarrega o que mudou.
 *
 * No grupo e no canal manual, o resumo traz "Silenciar", que abre a folha do
 * período (ou "Ativar avisos", com a conversa silenciada), e "Buscar", que abre
 * a busca filtrada pela conversa (AJUSTE-006; CHAT 22.11 a 22.13). Quem não
 * participa mais não silencia, como no menu da conversa.
 */
export default function ConversationDetailsScreen() {
  const { id } = useLocalSearchParams();
  const conversationId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const conversationPath = `/chat/${encodeURIComponent(conversationId ?? "")}`;
  const leave = useBackTo(conversationPath);
  const [confirm, setConfirm] = useState(null);
  const [notice, setNotice] = useState(null);

  const { data: conversation, error, isLoading, reload } = useServiceLoad(
    useCallback(() => getConversation(conversationId, context), [context, conversationId]),
    { onFocus: true },
  );
  const mute = useConversationMute(conversationId, context, { conversation });
  const [muteSheetOpen, setMuteSheetOpen] = useState(false);
  const [isUnmuting, setIsUnmuting] = useState(false);
  const [muteNotice, setMuteNotice] = useState(null);
  const hideMuteNotice = useCallback(() => setMuteNotice(null), []);
  const presentation = conversation ? describeConversation(conversation) : null;
  const isAutomatic = Boolean(presentation) && AUTOMATIC_KINDS.has(presentation.kind);
  const participants = useParticipantPages(conversationId, context, {
    enabled: Boolean(conversation) && !isAutomatic,
  });

  // SPEC-027 (T036): presença dos participantes exibidos, só no grupo.
  const isGroupConversation = presentation?.kind === CONVERSATION_KIND.GROUP;
  const presenceIds = useMemo(
    () => participants.items.map((participant) => participant.profile?.id).filter(Boolean),
    [participants.items],
  );
  const presenceOf = usePresence(presenceIds, { enabled: isGroupConversation });

  function reloadAll() {
    reload();
    participants.reload();
  }

  const noun = conversation ? conversationNounOf(conversation) : "canal";
  const pageTitle = noun === "grupo" ? "Detalhes do grupo" : "Detalhes do canal";

  if (isLoading || error || !conversation) {
    return (
      <View style={styles.screen}>
        <ScrollView contentContainerStyle={styles.content}>
          <PageHeading
            appearance={PAGE_HEADING_APPEARANCES.FRAME}
            backAccessibilityLabel="Voltar à conversa"
            onBack={leave}
            title="Detalhes"
          />
          {isLoading ? (
            <SkeletonList count={4} label="Carregando participantes…" />
          ) : (
            <ChatLoadFailure
              errorTitle="Não foi possível carregar o detalhe da conversa"
              failure={loadFailureOf(error)}
              onBack={() => router.dismissTo("/chat")}
              onRetry={reload}
            />
          )}
        </ScrollView>
      </View>
    );
  }

  const actions = groupActionsOf(conversation);
  const viewerId = context.userId;
  const isGroup = noun === "grupo";
  const canToggleAny = participants.items.some((participant) => canTogglePublication(conversation, participant));

  function showFailure(caught, { errorTitle }) {
    const failure = groupFailureOf(caught);

    switch (failure) {
      case GROUP_FAILURE.OFFLINE:
        setNotice({ ...offlineNoticeOf("concluir a ação"), tone: ALERT_TONES.WARNING });
        return failure;
      case GROUP_FAILURE.NOT_FOUND:
        reload();
        return failure;
      case GROUP_FAILURE.NOT_ALLOWED:
        setNotice({
          title: "Ação não disponível",
          description: isGroup
            ? "Só o dono do grupo adiciona e remove participantes."
            : "Esta ação não está disponível para você neste canal.",
        });
        reloadAll();
        return failure;
      case GROUP_FAILURE.FORBIDDEN:
        setNotice({
          title: "Ação não disponível",
          description: `Você não tem permissão para gerenciar este ${noun}.`,
        });
        reloadAll();
        return failure;
      case GROUP_FAILURE.USER_UNAVAILABLE:
        setNotice({
          title: "Participante indisponível",
          description: `A pessoa não participa mais do ${noun}.`,
        });
        reloadAll();
        return failure;
      default:
        setNotice({ title: errorTitle, description: "Tente novamente em alguns instantes." });
        return failure;
    }
  }

  async function removeParticipant(participant) {
    setNotice(null);

    try {
      await removeConversationParticipant(conversationId, participant.profile.id, context);
      reloadAll();
    } catch (caught) {
      showFailure(caught, { errorTitle: "Não foi possível remover o participante" });
    } finally {
      setConfirm(null);
    }
  }

  async function togglePublication(participant) {
    setNotice(null);

    try {
      await updateConversationParticipant(
        conversationId,
        participant.profile.id,
        { canPublish: !participant.canPublish },
        context,
      );
      reloadAll();
    } catch (caught) {
      showFailure(caught, { errorTitle: "Não foi possível mudar quem publica" });
    } finally {
      setConfirm(null);
    }
  }

  async function leaveConversationNow() {
    setNotice(null);

    try {
      await leaveConversation(conversationId, {}, context);
      setConfirm(null);
      // Quem saiu não vê mais a conversa: volta à lista.
      router.dismissTo("/chat");
    } catch (caught) {
      setConfirm(null);

      // Alguém entrou enquanto a confirmação estava aberta: agora há a quem
      // passar o grupo (cenário 3.6).
      if (groupFailureOf(caught) === GROUP_FAILURE.SUCCESSOR_REQUIRED) {
        router.push(`${conversationPath}/new-owner`);
        return;
      }

      showFailure(caught, { errorTitle: `Não foi possível sair do ${noun}` });
    }
  }

  function requestLeave() {
    setNotice(null);

    if (mustChooseSuccessor(conversation)) {
      router.push(`${conversationPath}/new-owner`);
      return;
    }

    setConfirm({ type: "leave" });
  }

  function openAddParticipants() {
    router.push(`${conversationPath}/add-participants`);
  }

  async function confirmMute(duration) {
    setNotice(null);

    try {
      const result = await mute.muteFor(duration);
      setMuteNotice(muteSuccessOf(result));
    } catch (caught) {
      showFailure(caught, { errorTitle: "Não foi possível silenciar a conversa" });
    } finally {
      // A folha cobre a tela: fecha também na falha, para o aviso aparecer.
      setMuteSheetOpen(false);
    }
  }

  async function activateNotifications() {
    setNotice(null);
    setIsUnmuting(true);

    try {
      await mute.unmute();
      setMuteNotice(UNMUTE_SUCCESS);
    } catch (caught) {
      showFailure(caught, { errorTitle: "Não foi possível ativar os avisos" });
    } finally {
      setIsUnmuting(false);
    }
  }

  function renderQuickActions() {
    // O canal automático não tem essas ações no resumo (CHAT 22.14).
    if (isAutomatic) return null;

    return (
      <View style={styles.quickActions}>
        {isFormerParticipant(conversation) ? null : (
          <QuickAction
            disabled={isUnmuting}
            hint={
              mute.isMuted
                ? "Volta a receber as notificações desta conversa"
                : "Escolhe por quanto tempo ficar sem notificações"
            }
            icon={mute.isMuted ? "bell" : "bell-off"}
            label={mute.isMuted ? "Ativar avisos" : "Silenciar"}
            onPress={mute.isMuted ? activateNotifications : () => setMuteSheetOpen(true)}
          />
        )}
        <QuickAction
          hint="Busca nas mensagens desta conversa"
          icon="search"
          label="Buscar"
          onPress={() => router.push(searchRouteOf(conversation))}
        />
        {actions.canAdd ? (
          <QuickAction
            hint={`Busca colegas ativos para adicionar ao ${noun}`}
            icon="user-plus"
            label="Adicionar"
            onPress={openAddParticipants}
          />
        ) : null}
      </View>
    );
  }

  function renderParticipants() {
    if (participants.isLoading) return <SkeletonList count={4} label="Carregando participantes…" />;

    if (participants.error) {
      return (
        <ChatLoadFailure
          errorTitle="Não foi possível carregar os participantes"
          failure={loadFailureOf(participants.error)}
          onBack={() => router.dismissTo("/chat")}
          onRetry={participants.reload}
        />
      );
    }

    const loadMoreFailure = loadFailureOf(participants.loadMoreError);

    return (
      <>
        <ListCard accessibilityLabel="Participantes">
          {participants.items.map((participant, index) => (
            <ParticipantRow
              isLast={index === participants.items.length - 1}
              key={participant.id}
              onRemove={
                canRemoveParticipant(conversation, participant, viewerId)
                  ? () => setConfirm({ type: "remove", participant })
                  : undefined
              }
              onTogglePublication={
                canTogglePublication(conversation, participant)
                  ? () => setConfirm({ type: "publication", participant })
                  : undefined
              }
              participant={participant}
              presence={isGroup ? presenceOf(participant.profile?.id) : null}
              publication={publicationLabelOf(conversation, participant) ?? undefined}
              viewerId={viewerId}
            />
          ))}
        </ListCard>
        {loadMoreFailure ? (
          <InlineAlert
            description={
              loadMoreFailure === LOAD_FAILURE.OFFLINE
                ? "Verifique sua internet e tente novamente."
                : "Tente novamente em alguns instantes."
            }
            title={
              loadMoreFailure === LOAD_FAILURE.OFFLINE
                ? "Sem conexão"
                : "Não foi possível carregar mais participantes"
            }
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {participants.hasMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={loadMoreFailure ? "Tentar novamente" : "Carregar mais participantes"}
            loading={participants.isLoadingMore}
            loadingLabel="Carregando…"
            onPress={participants.loadMore}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.inlineButton}
          />
        ) : null}
        {isGroup && !actions.canAdd ? <Caption>Só o dono adiciona e remove participantes.</Caption> : null}
        {isGroup ? null : <Caption>{CHANNEL_PRESENCE_CAPTION}</Caption>}
        {canToggleAny ? <Caption>Toque em um participante para liberar ou retirar a publicação.</Caption> : null}
      </>
    );
  }

  function renderAutomaticChannel() {
    const isGeneral = presentation.kind === CONVERSATION_KIND.GENERAL_CHANNEL;
    const count = conversation.participantsCount;

    return (
      <>
        {/* Só a quantidade, sem a lista (DEC-026 q2). */}
        <InfoNote message="Este canal acompanha a sua lotação. Não é possível sair dele." />
        {typeof count === "number" ? (
          <ListCard>
            <OptionRow
              chevron={false}
              description={
                isGeneral ? "Todos os colaboradores ativos da rede" : "Colaboradores lotados na propriedade"
              }
              icon="users"
              title={count === 1 ? "1 participante" : `${formatCount(count)} participantes`}
            />
          </ListCard>
        ) : null}
        <Caption>{CHANNEL_PRESENCE_CAPTION}</Caption>
      </>
    );
  }

  const isLastParticipant = (conversation.participantsCount ?? 0) <= 1;
  const confirmName = confirm?.participant ? counterpartNameOf(confirm.participant.profile) : "";
  // Frases com o nome da pessoa, sem pronome (DEC-026 q7).
  const modal =
    confirm?.type === "remove"
      ? {
          iconName: "alert-triangle",
          title: `Remover ${confirmName} do ${noun}?`,
          description: `${confirmName} deixa de receber as mensagens novas e não poderá mais escrever no ${noun}.`,
          primaryAction: {
            label: "Sim, remover",
            buttonStyle: BUTTON_STYLES.DANGER,
            onPress: () => removeParticipant(confirm.participant),
          },
          secondaryLabel: "Cancelar",
        }
      : confirm?.type === "publication"
        ? confirm.participant.canPublish
          ? {
              iconName: "megaphone",
              title: `Retirar a publicação de ${confirmName}?`,
              description: `${confirmName} deixa de escrever no canal ${presentation.title} e passa a só ler.`,
              primaryAction: {
                label: "Sim, retirar publicação",
                buttonStyle: BUTTON_STYLES.DANGER,
                onPress: () => togglePublication(confirm.participant),
              },
              secondaryLabel: "Cancelar",
            }
          : {
              iconName: "megaphone",
              title: `Liberar ${confirmName} para publicar?`,
              description: `${confirmName} passa a escrever no canal ${presentation.title}. Para retirar a publicação, toque no participante de novo e confirme.`,
              primaryAction: {
                label: "Sim, liberar publicação",
                onPress: () => togglePublication(confirm.participant),
              },
              secondaryLabel: "Cancelar",
            }
        : confirm?.type === "leave"
          ? {
              iconName: "alert-triangle",
              title: `Sair do ${noun}?`,
              description: isLastParticipant
                ? `Você é o último participante: o ${noun} deixa de aparecer.`
                : isGroup
                  ? "Você deixa de receber as mensagens novas. Os participantes verão que você saiu."
                  : "Você deixa de receber as mensagens do canal.",
              primaryAction: {
                label: `Sim, sair do ${noun}`,
                buttonStyle: BUTTON_STYLES.DANGER,
                onPress: leaveConversationNow,
              },
              secondaryLabel: `Continuar no ${noun}`,
            }
          : null;

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar à conversa"
          onBack={leave}
          title={pageTitle}
        />
        <View style={styles.summary}>
          <ConversationIcon presentation={presentation} size={64} />
          <Text accessibilityRole="header" style={styles.summaryTitle}>
            {presentation.title}
          </Text>
          <Text style={styles.summaryLine}>{summaryLineOf(conversation, presentation)}</Text>
          {renderQuickActions()}
        </View>
        {notice ? (
          <InlineAlert
            description={notice.description}
            title={notice.title}
            tone={notice.tone ?? ALERT_TONES.DANGER}
          />
        ) : null}
        {isAutomatic ? (
          renderAutomaticChannel()
        ) : (
          <>
            <SectionLabel
              right={
                actions.canAdd ? (
                  <Pressable
                    accessibilityHint={`Busca colegas ativos para adicionar ao ${noun}`}
                    accessibilityRole="button"
                    hitSlop={8}
                    onPress={openAddParticipants}
                    style={({ pressed }) => [styles.addLink, pressed && styles.pressed]}
                  >
                    <Icon color={colors.brand.primary} name="user-plus" size={16} />
                    <Text style={styles.addLinkText}>Adicionar</Text>
                  </Pressable>
                ) : null
              }
            >
              {`PARTICIPANTES · ${formatCount(conversation.participantsCount ?? participants.totalItems)}`}
            </SectionLabel>
            {renderParticipants()}
          </>
        )}
        {actions.canLeave ? (
          <ListCard>
            <View style={styles.leaveRow}>
              <OptionRow
                chevron={false}
                danger
                description={mustChooseSuccessor(conversation) ? "Antes de sair, você escolhe o novo dono" : undefined}
                icon="logout"
                onPress={requestLeave}
                title={`Sair do ${noun}`}
              />
            </View>
          </ListCard>
        ) : null}
      </ScrollView>
      <FloatingNotice isProminent message={muteNotice} onHide={hideMuteNotice} />
      <MuteDurationSheet
        onClose={() => setMuteSheetOpen(false)}
        onConfirm={confirmMute}
        visible={muteSheetOpen}
      />
      <AppModal
        description={modal?.description}
        iconName={modal?.iconName}
        iconColor={modal?.iconName === "megaphone" ? colors.brand.primary : undefined}
        onRequestClose={() => setConfirm(null)}
        primaryAction={modal?.primaryAction}
        secondaryAction={{ label: modal?.secondaryLabel ?? "Cancelar" }}
        title={modal?.title}
        visible={Boolean(modal)}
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
    paddingTop: 11,
    gap: 16,
  },
  summary: {
    alignItems: "center",
    gap: 8,
    paddingVertical: 24,
    paddingHorizontal: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  summaryTitle: {
    ...typography.h5,
    ...fontVariants.inter.bold,
    marginTop: 8,
    color: colors.text.heading,
    textAlign: "center",
  },
  summaryLine: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
    textAlign: "center",
  },
  // Quebra a linha com a letra grande do sistema, sem cortar os nomes.
  quickActions: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "center",
    columnGap: 24,
    rowGap: 12,
    marginTop: 4,
  },
  quickAction: { alignItems: "center", gap: 6 },
  quickIcon: {
    width: 44,
    height: 44,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 22,
    backgroundColor: colors.surface.tint,
  },
  quickLabel: { fontSize: 13, lineHeight: 19, ...fontVariants.inter.medium, color: colors.text.secondary },
  pressed: { opacity: 0.72 },
  addLink: { flexDirection: "row", alignItems: "center", gap: 6 },
  addLinkText: { ...typography.p, ...fontVariants.inter.semiBold, color: colors.brand.primary },
  leaveRow: { marginVertical: -4 },
  inlineButton: { alignSelf: "center", borderRadius: 10 },
});
