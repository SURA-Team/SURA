import { router } from "expo-router";
import { useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ScreenHeader from "@/components/ui/ScreenHeader";
import TextField from "@/components/ui/TextField";
import ColleaguePicker from "@/features/chat/components/ColleaguePicker";
import { counterpartNameOf, LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import {
  CONVERSATION_NAME_MAX_LENGTH,
  CREATE_KIND,
  GROUP_FAILURE,
  groupFailureOf,
  normalizeConversationName,
  offlineNoticeOf,
  unavailableNoticeOf,
  unavailableUserIdsOf,
  validateGroupForm,
  validationFieldOf,
} from "@/features/chat/group-model";
import useColleaguePicker from "@/features/chat/useColleaguePicker";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { createGroup } from "@/services/chat/chat-service";
import { colors } from "@/theme";

// Textos e operação de cada tipo. O canal manual (`createChannel`, com a escolha
// de quem publica e só com `chat.channels.create`) entra aqui na Fase 6 (T074).
const KIND_CONFIG = Object.freeze({
  [CREATE_KIND.GROUP]: {
    title: "Criar grupo",
    subtitle: "Dê um nome ao grupo e escolha os participantes. Você fica como dono.",
    nameLabel: "Nome do grupo",
    namePlaceholder: "Ex.: Turno da noite",
    submitLabel: "Criar grupo",
    offlineAction: "criar o grupo",
    errorTitle: "Não foi possível criar o grupo",
    // A fachada é lida a cada envio, e não guardada na carga do módulo.
    create: (input, context) => createGroup(input, context),
  },
});

/**
 * Criar grupo ou canal (SPEC-022, história 3; CHAT 22.07 a 22.10 e 22.29):
 * nome, de 1 a 80 caracteres e sem os espaços das pontas, e participantes
 * pela busca de colegas ativos. Ao concluir, o grupo abre no lugar desta tela
 * (cenário 3.1).
 *
 * A falta de nome ou de participante aparece antes do envio; o servidor confere
 * de novo (`VALIDATION_ERROR`). Colegas recusados pelo 409
 * `CONVERSATION_USER_UNAVAILABLE` saem da seleção, com o aviso. Sem conexão, a
 * criação fica bloqueada até a conexão voltar (CHAT 22.29).
 */
export default function CreateConversationScreen() {
  const kind = CREATE_KIND.GROUP;
  const config = KIND_CONFIG[kind];
  const context = useServiceContext();
  const leave = useBackTo("/chat");
  const picker = useColleaguePicker(context);
  const [name, setName] = useState("");
  const [errors, setErrors] = useState({});
  const [notice, setNotice] = useState(null);
  const [isOfflineBlocked, setIsOfflineBlocked] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // A busca que não chega ao servidor também bloqueia a criação.
  const isSearchOffline = loadFailureOf(picker.results.error) === LOAD_FAILURE.OFFLINE;
  const isBlocked = isOfflineBlocked || isSearchOffline;
  const offlineNotice = isBlocked ? offlineNoticeOf(config.offlineAction) : null;

  function handleNameChange(value) {
    setName(value);
    if (errors.name) setErrors((current) => ({ ...current, name: undefined }));
  }

  function handleToggle(profile) {
    picker.toggle(profile);
    if (errors.participants) setErrors((current) => ({ ...current, participants: undefined }));
  }

  function retryAfterOffline() {
    setIsOfflineBlocked(false);
    setNotice(null);
    picker.results.reload();
  }

  async function submit() {
    if (isSubmitting || isBlocked) return;

    const formErrors = validateGroupForm({ name, participantIds: picker.selectedIds });
    setErrors(formErrors);
    setNotice(null);
    if (Object.keys(formErrors).length > 0) return;

    setIsSubmitting(true);

    try {
      const conversation = await config.create(
        { name: normalizeConversationName(name), participantIds: picker.selectedIds },
        context,
      );
      // O grupo toma o lugar da criação: voltar dele leva à lista.
      router.replace(`/chat/${encodeURIComponent(conversation.id)}`);
    } catch (caught) {
      setIsSubmitting(false);
      handleFailure(caught);
    }
  }

  function handleFailure(caught) {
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
          title: "Não é possível criar grupos",
          description: "Seu acesso ao Chat ainda não está ativo.",
        });
        return;
      case GROUP_FAILURE.VALIDATION: {
        const field = validationFieldOf(caught);
        if (field === "name") {
          setErrors({ name: `Informe um nome de 1 a ${CONVERSATION_NAME_MAX_LENGTH} caracteres.` });
          return;
        }
        if (field === "participantIds") {
          setErrors({ participants: "Confira os participantes escolhidos." });
          return;
        }
        setNotice({ title: config.errorTitle, description: "Confira os dados e tente novamente." });
        return;
      }
      default:
        setNotice({ title: config.errorTitle, description: "Tente novamente em alguns instantes." });
    }
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <BackButton accessibilityLabel="Voltar às conversas" onPress={leave} />
        <ScreenHeader subtitle={config.subtitle} title={config.title} />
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
        <TextField
          autoCapitalize="sentences"
          editable={!isSubmitting}
          error={errors.name}
          hint={`De 1 a ${CONVERSATION_NAME_MAX_LENGTH} caracteres.`}
          label={config.nameLabel.toUpperCase()}
          maxLength={CONVERSATION_NAME_MAX_LENGTH}
          onChangeText={handleNameChange}
          placeholder={config.namePlaceholder}
          value={name}
        />
        <ColleaguePicker
          disabled={isSubmitting}
          error={errors.participants}
          picker={{ ...picker, toggle: handleToggle }}
        />
        <Button
          disabled={isBlocked}
          label={config.submitLabel}
          loading={isSubmitting}
          loadingLabel="Criando…"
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
