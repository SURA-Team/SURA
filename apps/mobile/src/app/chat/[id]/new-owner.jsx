import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FieldError from "@/components/ui/FieldError";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { ActionBar, ListCard, OfflineBanner } from "@/features/chat/components/ChatParts";
import ColleagueRow, { COLLEAGUE_SELECTION } from "@/features/chat/components/ColleagueRow";
import {
  counterpartNameOf,
  LOAD_FAILURE,
  loadFailureOf,
} from "@/features/chat/conversation-presentation";
import {
  conversationNounOf,
  GROUP_FAILURE,
  groupFailureOf,
  successorCandidatesOf,
} from "@/features/chat/group-model";
import useParticipantPages from "@/features/chat/useParticipantPages";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { getConversation, leaveConversation } from "@/services/chat/chat-service";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Sair do grupo ou do canal manual: escolher o novo dono (SPEC-022, cenários
 * 3.6 e 4.6; CHAT 22.17 e 22.27). O dono escolhe, entre os participantes
 * vigentes, quem passa a ser o dono e toca em "Transferir e sair"; a saída
 * ainda pede a confirmação (CHAT 22.16 e 22.26). O grupo nunca fica sem dono
 * enquanto tiver participantes.
 *
 * A regra é do servidor: se a pessoa escolhida saiu nesse meio-tempo, o 409
 * `CONVERSATION_OWNER_SUCCESSOR_REQUIRED` vira aviso e a lista recarrega. Sem
 * conexão, a saída fica bloqueada até a conexão voltar.
 */
export default function ChooseNewOwnerScreen() {
  const { id } = useLocalSearchParams();
  const conversationId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const leave = useBackTo(`/chat/${encodeURIComponent(conversationId ?? "")}/details`);
  const [chosen, setChosen] = useState(null);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [isOfflineBlocked, setIsOfflineBlocked] = useState(false);
  const [isConfirming, setIsConfirming] = useState(false);

  const { data: conversation, error: loadError, isLoading, reload } = useServiceLoad(
    useCallback(() => getConversation(conversationId, context), [context, conversationId]),
  );
  const participants = useParticipantPages(conversationId, context, { enabled: Boolean(conversation) });

  if (isLoading || loadError || !conversation) {
    return (
      <View style={styles.screen}>
        <ScrollView contentContainerStyle={styles.content}>
          <PageHeading
            appearance={PAGE_HEADING_APPEARANCES.FRAME}
            backAccessibilityLabel="Voltar aos participantes"
            onBack={leave}
            title="Escolha o novo dono"
          />
          {isLoading ? (
            <SkeletonList count={4} label="Carregando participantes…" />
          ) : (
            <ChatLoadFailure
              errorTitle="Não foi possível carregar os participantes"
              failure={loadFailureOf(loadError)}
              onBack={() => router.dismissTo("/chat")}
              onRetry={reload}
            />
          )}
        </ScrollView>
      </View>
    );
  }

  const noun = conversationNounOf(conversation);
  const candidates = successorCandidatesOf(participants.items, context.userId);
  const isReady = !participants.isLoading && !participants.error;
  const hasCandidates = candidates.length > 0;
  const chosenName = chosen ? counterpartNameOf(chosen.profile) : null;

  function choose(profile) {
    setChosen(candidates.find((participant) => participant.profile.id === profile.id) ?? null);
    setError(null);
  }

  function requestLeave() {
    if (isOfflineBlocked) return;

    setNotice(null);
    if (hasCandidates && !chosen) {
      setError("Escolha quem passa a ser o dono.");
      return;
    }

    setIsConfirming(true);
  }

  function retryAfterOffline() {
    setIsOfflineBlocked(false);
    setNotice(null);
    participants.reload();
  }

  async function leaveNow() {
    try {
      await leaveConversation(conversationId, chosen ? { newOwnerId: chosen.profile.id } : {}, context);
      setIsConfirming(false);
      // Quem saiu não vê mais a conversa: volta à lista.
      router.dismissTo("/chat");
    } catch (caught) {
      setIsConfirming(false);

      switch (groupFailureOf(caught)) {
        case GROUP_FAILURE.OFFLINE:
          setIsOfflineBlocked(true);
          return;
        case GROUP_FAILURE.SUCCESSOR_REQUIRED:
          setChosen(null);
          setNotice({
            title: "Escolha outro participante",
            description: `${chosenName ?? "A pessoa escolhida"} não participa mais do ${noun}. Escolha quem passa a ser o dono.`,
          });
          participants.reload();
          return;
        case GROUP_FAILURE.NOT_FOUND:
          setNotice({
            title: "Conversa não encontrada",
            description: "Ela pode ter sido encerrada ou você não participa mais dela.",
          });
          return;
        default:
          setNotice({
            title: `Não foi possível sair do ${noun}`,
            description: "Tente novamente em alguns instantes.",
          });
      }
    }
  }

  function renderCandidates() {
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

    if (!hasCandidates) {
      return (
        <Text style={styles.hint}>{`Você é o último participante: o ${noun} deixa de aparecer quando você sair.`}</Text>
      );
    }

    const loadMoreFailure = loadFailureOf(participants.loadMoreError);

    return (
      <>
        <ListCard accessibilityLabel="Participantes que podem ser o novo dono">
          {candidates.map((participant, index) => (
            <ColleagueRow
              accessibilityHint="Escolhe este participante como o novo dono"
              disabled={isOfflineBlocked}
              isLast={index === candidates.length - 1}
              key={participant.id}
              onPress={choose}
              profile={participant.profile}
              selected={chosen?.profile.id === participant.profile.id}
              selection={COLLEAGUE_SELECTION.SINGLE}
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
      </>
    );
  }

  const subtitle =
    noun === "grupo"
      ? "Você é o dono deste grupo. Antes de sair, escolha quem vai cuidar dele — o grupo não fica sem dono."
      : "Você é o dono deste canal. Antes de sair, escolha quem vai gerenciá-lo — o canal não fica sem dono.";

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        {isOfflineBlocked ? (
          <OfflineBanner message={`Sem conexão. A saída do ${noun} fica bloqueada até a conexão voltar.`} />
        ) : null}
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar aos participantes"
          onBack={leave}
          subtitle={subtitle}
          title="Escolha o novo dono"
        />
        {isOfflineBlocked ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Tentar novamente"
            onPress={retryAfterOffline}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.inlineButton}
          />
        ) : null}
        {notice ? (
          <InlineAlert description={notice.description} title={notice.title} tone={ALERT_TONES.DANGER} />
        ) : null}
        {renderCandidates()}
        <FieldError message={error} />
      </ScrollView>
      <ActionBar
        action={{
          buttonStyle: BUTTON_STYLES.DANGER,
          disabled: !isReady || isOfflineBlocked,
          label: hasCandidates ? "Transferir e sair" : `Sair do ${noun}`,
          onPress: requestLeave,
        }}
        secondaryAction={{ label: "Cancelar", onPress: leave }}
      />
      <AppModal
        description={
          chosenName
            ? `${chosenName} passa a ser o dono do ${noun}. Você deixa de receber as mensagens novas.`
            : `Você é o último participante: o ${noun} deixa de aparecer.`
        }
        iconName="alert-triangle"
        onRequestClose={() => setIsConfirming(false)}
        primaryAction={{ label: `Sim, sair do ${noun}`, buttonStyle: BUTTON_STYLES.DANGER, onPress: leaveNow }}
        secondaryAction={{ label: `Continuar no ${noun}` }}
        title={`Sair do ${noun}?`}
        visible={isConfirming}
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
  hint: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  inlineButton: { alignSelf: "center", borderRadius: 10 },
});
