import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { ActionBar, OfflineBanner } from "@/features/chat/components/ChatParts";
import { ColleagueResults, SelectedColleagues } from "@/features/chat/components/ColleaguePicker";
import {
  counterpartNameOf,
  describeConversation,
  DETAIL_SEPARATOR,
  LOAD_FAILURE,
  loadFailureOf,
  participantsLabelOf,
} from "@/features/chat/conversation-presentation";
import {
  conversationNounOf,
  GROUP_FAILURE,
  groupFailureOf,
  PARTICIPANTS_PER_REQUEST_MAX,
  unavailableNoticeOf,
  unavailableUserIdsOf,
} from "@/features/chat/group-model";
import { RESTRICTED_PARTICIPANTS_CAPTION } from "@/features/chat/request-model";
import useColleaguePicker from "@/features/chat/useColleaguePicker";
import useParticipantPages from "@/features/chat/useParticipantPages";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { addConversationParticipants, getConversation } from "@/services/chat/chat-service";
import { colors } from "@/theme";

/**
 * Adicionar participantes (SPEC-022, cenário 3.2; CHAT 22.23), aberta pelo
 * "Adicionar" do detalhe: busca de colegas ativos e `addConversationParticipants`.
 * Quem já participa aparece apagado, com "Já participa do grupo", entre os
 * participantes já carregados; o servidor também o ignora, sem erro. Ao
 * concluir, volta ao detalhe, que recarrega os participantes.
 *
 * Só o dono chega aqui pelo detalhe, mas a regra é do servidor: a recusa vira
 * aviso. Sem conexão, a adição fica bloqueada até a conexão voltar.
 *
 * A busca só aparece depois que a conversa carrega, para os textos dizerem
 * "grupo" ou "canal" certo; se ela não carregar, a tela mostra a falha com
 * "Tentar novamente", como a escolha do novo dono.
 */
export default function AddParticipantsScreen() {
  const { id } = useLocalSearchParams();
  const conversationId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const leave = useBackTo(`/chat/${encodeURIComponent(conversationId ?? "")}/details`);
  const {
    data: conversation,
    error: loadError,
    isLoading,
    reload,
  } = useServiceLoad(useCallback(() => getConversation(conversationId, context), [context, conversationId]));
  const picker = useColleaguePicker(context);
  const participants = useParticipantPages(conversationId, context, { enabled: Boolean(conversation) });
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [isOfflineBlocked, setIsOfflineBlocked] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (isLoading || loadError || !conversation) {
    return (
      <View style={styles.screen}>
        <ScrollView contentContainerStyle={styles.content}>
          <PageHeading
            appearance={PAGE_HEADING_APPEARANCES.FRAME}
            backAccessibilityLabel="Voltar aos participantes"
            onBack={leave}
            title="Adicionar participantes"
          />
          {isLoading ? (
            <SkeletonList count={4} label="Carregando a conversa…" />
          ) : (
            <ChatLoadFailure
              errorTitle="Não foi possível carregar a conversa"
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

  const isSearchOffline = loadFailureOf(picker.results.error) === LOAD_FAILURE.OFFLINE;
  const isBlocked = isOfflineBlocked || isSearchOffline;
  const count = picker.selected.length;

  function handleToggle(profile) {
    picker.toggle(profile);
    setError(null);
  }

  function retryAfterOffline() {
    setIsOfflineBlocked(false);
    setNotice(null);
    picker.results.reload();
  }

  async function submit() {
    if (isSubmitting || isBlocked) return;

    setNotice(null);
    if (count === 0) {
      setError("Escolha pelo menos um participante");
      return;
    }
    if (count > PARTICIPANTS_PER_REQUEST_MAX) {
      setError(`Escolha até ${PARTICIPANTS_PER_REQUEST_MAX} participantes por vez.`);
      return;
    }

    setIsSubmitting(true);

    try {
      await addConversationParticipants(conversationId, { userIds: picker.selectedIds }, context);
      leave();
    } catch (caught) {
      setIsSubmitting(false);

      switch (groupFailureOf(caught)) {
        case GROUP_FAILURE.OFFLINE:
          setIsOfflineBlocked(true);
          return;
        case GROUP_FAILURE.USER_UNAVAILABLE: {
          const removed = picker.removeIds(unavailableUserIdsOf(caught));
          setNotice(unavailableNoticeOf(removed.map(counterpartNameOf)));
          picker.results.reload();
          return;
        }
        case GROUP_FAILURE.NOT_ALLOWED:
          setNotice({
            title: "Ação não disponível",
            description: "Só o dono adiciona participantes.",
          });
          return;
        case GROUP_FAILURE.RESTRICTED_PROFILE:
          setNotice({
            title: "Não foi possível adicionar os participantes",
            description: RESTRICTED_PARTICIPANTS_CAPTION,
          });
          picker.results.reload();
          return;
        case GROUP_FAILURE.FORBIDDEN:
          // Canal manual de outro dono sem `chat.channels.manage` (ADR-019).
          setNotice({
            title: "Ação não disponível",
            description: "Você não tem permissão para gerenciar este canal.",
          });
          return;
        case GROUP_FAILURE.NOT_FOUND:
          setNotice({
            title: "Conversa não encontrada",
            description: "Ela pode ter sido encerrada ou você não participa mais dela.",
          });
          return;
        default:
          setNotice({
            title: "Não foi possível adicionar os participantes",
            description: "Tente novamente em alguns instantes.",
          });
      }
    }
  }

  const subtitle = conversation
    ? `${[describeConversation(conversation).title, participantsLabelOf(conversation)]
        .filter(Boolean)
        .join(DETAIL_SEPARATOR)}. Quem você adicionar passa a receber as mensagens novas.`
    : "Quem você adicionar passa a receber as mensagens novas.";

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        {isBlocked ? (
          <OfflineBanner message="Sem conexão. A adição de participantes fica bloqueada até a conexão voltar." />
        ) : null}
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar aos participantes"
          onBack={leave}
          subtitle={subtitle}
          title="Adicionar participantes"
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
        <View style={styles.formCard}>
          <SelectedColleagues
            disabled={isSubmitting}
            error={error}
            label="Novo participante"
            picker={{ ...picker, toggle: handleToggle }}
          />
        </View>
        <ColleagueResults
          disabled={isSubmitting}
          lockedIds={participants.items.map((participant) => participant.id)}
          caption={RESTRICTED_PARTICIPANTS_CAPTION}
          lockedNote={`Já participa do ${noun}`}
          picker={{ ...picker, toggle: handleToggle }}
        />
      </KeyboardAwareScrollView>
      <ActionBar
        action={{
          disabled: isBlocked,
          label: `Adicionar ao ${noun}`,
          loading: isSubmitting,
          loadingLabel: "Adicionando…",
          onPress: submit,
        }}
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
  inlineButton: { alignSelf: "center", borderRadius: 10 },
  formCard: {
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
});
