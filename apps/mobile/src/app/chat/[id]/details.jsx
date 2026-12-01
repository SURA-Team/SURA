import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import ParticipantRow from "@/features/chat/components/ParticipantRow";
import {
  counterpartNameOf,
  describeConversation,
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
import useParticipantPages from "@/features/chat/useParticipantPages";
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

/**
 * Detalhe do grupo ou canal (SPEC-022, história 3; CHAT 22.11 a 22.16):
 * participantes, com o dono primeiro, e as ações que `viewer` permite.
 *
 * - "Adicionar" e "Remover" só com `viewer.canManageParticipants` (cenário
 *   3.4); remover pede confirmação (CHAT 22.15).
 * - No canal manual, cada participante aparece como "Publica" ou "Só lê", e
 *   quem gerencia (o dono ou `chat.channels.manage`) libera ou retira a
 *   publicação, com confirmação (cenário 4.3, CHAT 22.13 e 22.24).
 * - "Sair" só com `viewer.canLeave`: no canal geral e no da propriedade, a
 *   opção não existe (cenário 4.5). Sair pede confirmação (CHAT 22.16 e
 *   22.26); o dono com outros participantes escolhe antes o novo dono
 *   (cenários 3.6 e 4.6, CHAT 22.17 e 22.27).
 *
 * As regras ficam no servidor (princípio VIII): uma recusa vira aviso, e a tela
 * recarrega o que mudou.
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
  const participants = useParticipantPages(conversationId, context, { enabled: Boolean(conversation) });

  function reloadAll() {
    reload();
    participants.reload();
  }

  if (isLoading || error || !conversation) {
    return (
      <View style={styles.screen}>
        <ScrollView contentContainerStyle={styles.content}>
          <BackButton accessibilityLabel="Voltar à conversa" onPress={leave} />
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

  const presentation = describeConversation(conversation);
  const noun = conversationNounOf(conversation);
  const actions = groupActionsOf(conversation);
  const viewerId = context.userId;
  const ownerName = conversation.owner ? counterpartNameOf(conversation.owner) : null;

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
          description:
            noun === "grupo"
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
        <View accessibilityLabel="Participantes" style={styles.list}>
          {participants.items.map((participant) => (
            <ParticipantRow
              key={participant.id}
              onTogglePublication={
                canTogglePublication(conversation, participant)
                  ? () => setConfirm({ type: "publication", participant })
                  : undefined
              }
              publication={publicationLabelOf(conversation, participant) ?? undefined}
              onRemove={
                canRemoveParticipant(conversation, participant, viewerId)
                  ? () => setConfirm({ type: "remove", participant })
                  : undefined
              }
              participant={participant}
              viewerId={viewerId}
            />
          ))}
        </View>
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
      </>
    );
  }

  const isLastParticipant = (conversation.participantsCount ?? 0) <= 1;
  const modal =
    confirm?.type === "remove"
      ? {
          title: "Remover participante?",
          description: `${counterpartNameOf(confirm.participant.profile)} deixa de participar do ${noun} e não o vê mais na lista.`,
          primaryAction: {
            label: "Remover",
            buttonStyle: BUTTON_STYLES.DANGER,
            onPress: () => removeParticipant(confirm.participant),
          },
        }
      : confirm?.type === "publication"
        ? confirm.participant.canPublish
          ? {
              title: "Retirar a publicação?",
              description: `${counterpartNameOf(confirm.participant.profile)} deixa de escrever no canal e passa a só ler.`,
              primaryAction: {
                label: "Retirar",
                buttonStyle: BUTTON_STYLES.DANGER,
                onPress: () => togglePublication(confirm.participant),
              },
            }
          : {
              title: "Liberar a publicação?",
              description: `${counterpartNameOf(confirm.participant.profile)} passa a escrever no canal.`,
              primaryAction: {
                label: "Liberar",
                onPress: () => togglePublication(confirm.participant),
              },
            }
      : confirm?.type === "leave"
        ? {
            title: `Sair do ${noun}?`,
            description: isLastParticipant
              ? `Você é o último participante: o ${noun} deixa de aparecer.`
              : "Você deixa de receber as mensagens novas, e os demais participantes veem que você saiu.",
            primaryAction: {
              label: `Sair do ${noun}`,
              buttonStyle: BUTTON_STYLES.DANGER,
              onPress: leaveConversationNow,
            },
          }
        : null;

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <BackButton accessibilityLabel="Voltar à conversa" onPress={leave} />
        <ScreenHeader
          subtitle={[presentation.typeLabel, participantsLabelOf(conversation)].filter(Boolean).join(" • ")}
          title={presentation.title}
        />
        {ownerName ? <Text style={styles.owner}>{`Dono: ${ownerName}`}</Text> : null}
        {notice ? (
          <InlineAlert
            description={notice.description}
            title={notice.title}
            tone={notice.tone ?? ALERT_TONES.DANGER}
          />
        ) : null}
        <View style={styles.sectionHeading}>
          <Text accessibilityRole="header" style={styles.sectionTitle}>
            Participantes
          </Text>
          {actions.canAdd ? (
            <Button
              accessibilityHint={`Busca colegas ativos para adicionar ao ${noun}`}
              buttonStyle={BUTTON_STYLES.OUTLINE}
              iconLeft="user-plus"
              label="Adicionar"
              onPress={() => router.push(`${conversationPath}/add-participants`)}
              size={BUTTON_SIZES.SMALL}
              style={styles.inlineButton}
            />
          ) : null}
        </View>
        {renderParticipants()}
        {actions.canLeave ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            iconLeft="logout"
            label={`Sair do ${noun}`}
            onPress={requestLeave}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.leave}
          />
        ) : null}
      </ScrollView>
      <AppModal
        description={modal?.description}
        iconName="alert"
        onRequestClose={() => setConfirm(null)}
        primaryAction={modal?.primaryAction}
        secondaryAction={{ label: "Cancelar" }}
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
    paddingTop: 16,
    gap: 16,
  },
  owner: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  sectionHeading: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  sectionTitle: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.heading,
  },
  list: {
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
  },
  inlineButton: { alignSelf: "center", borderRadius: 10 },
  leave: { alignSelf: "flex-start", borderRadius: 10 },
});
