import { useLocalSearchParams } from "expo-router";
import { useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ScreenHeader from "@/components/ui/ScreenHeader";
import ColleaguePicker from "@/features/chat/components/ColleaguePicker";
import { counterpartNameOf, LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import {
  GROUP_FAILURE,
  groupFailureOf,
  offlineNoticeOf,
  PARTICIPANTS_PER_REQUEST_MAX,
  unavailableNoticeOf,
  unavailableUserIdsOf,
} from "@/features/chat/group-model";
import useColleaguePicker from "@/features/chat/useColleaguePicker";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { addConversationParticipants } from "@/services/chat/chat-service";
import { colors } from "@/theme";

/**
 * Adicionar participantes (SPEC-022, cenário 3.2; CHAT 22.23), aberta pelo
 * "Adicionar" do detalhe: busca de colegas ativos e `addConversationParticipants`.
 * Quem já participa é ignorado pelo servidor, sem erro. Ao concluir, volta ao
 * detalhe, que recarrega os participantes.
 *
 * Só o dono chega aqui pelo detalhe, mas a regra é do servidor: a recusa vira
 * aviso. Sem conexão, a adição fica bloqueada até a conexão voltar.
 */
export default function AddParticipantsScreen() {
  const { id } = useLocalSearchParams();
  const conversationId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const leave = useBackTo(`/chat/${encodeURIComponent(conversationId ?? "")}/details`);
  const picker = useColleaguePicker(context);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [isOfflineBlocked, setIsOfflineBlocked] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const isSearchOffline = loadFailureOf(picker.results.error) === LOAD_FAILURE.OFFLINE;
  const isBlocked = isOfflineBlocked || isSearchOffline;
  const offlineNotice = isBlocked ? offlineNoticeOf("adicionar participantes") : null;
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
      setError("Escolha ao menos um participante.");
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

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <BackButton accessibilityLabel="Voltar aos participantes" onPress={leave} />
        <ScreenHeader
          subtitle="Busque colegas ativos pelo nome. Quem já participa continua como está."
          title="Adicionar participantes"
        />
        {offlineNotice ? (
          <View style={styles.notice}>
            <InlineAlert
              description={offlineNotice.description}
              title={offlineNotice.title}
              tone={ALERT_TONES.WARNING}
            />
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Tentar novamente"
              onPress={retryAfterOffline}
              size={BUTTON_SIZES.MEDIUM}
              style={styles.inlineButton}
            />
          </View>
        ) : null}
        {notice ? (
          <InlineAlert description={notice.description} title={notice.title} tone={ALERT_TONES.DANGER} />
        ) : null}
        <ColleaguePicker
          disabled={isSubmitting}
          error={error}
          picker={{ ...picker, toggle: handleToggle }}
        />
        <Button
          disabled={isBlocked}
          label={count > 0 ? `Adicionar (${count})` : "Adicionar"}
          loading={isSubmitting}
          loadingLabel="Adicionando…"
          onPress={submit}
          size={BUTTON_SIZES.LARGE}
          style={styles.submit}
        />
      </KeyboardAwareScrollView>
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
  notice: { gap: 12 },
  inlineButton: { alignSelf: "center", borderRadius: 10 },
  submit: { borderRadius: 12 },
});
