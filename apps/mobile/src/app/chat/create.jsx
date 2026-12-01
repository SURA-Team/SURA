import { router } from "expo-router";
import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import CheckboxGroup from "@/components/ui/CheckboxGroup";
import ChipGroup from "@/components/ui/ChipGroup";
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
  publishersWithin,
  unavailableNoticeOf,
  unavailableUserIdsOf,
  validateGroupForm,
  validationFieldOf,
} from "@/features/chat/group-model";
import useColleaguePicker from "@/features/chat/useColleaguePicker";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { createChannel, createGroup } from "@/services/chat/chat-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants, typography } from "@/theme";

// Textos e operação de cada tipo. A fachada é lida a cada envio, e não guardada
// na carga do módulo.
const KIND_CONFIG = Object.freeze({
  [CREATE_KIND.GROUP]: {
    noun: "grupo",
    optionLabel: "Grupo",
    title: "Criar grupo",
    subtitle: "Dê um nome ao grupo e escolha os participantes. Você fica como dono.",
    nameLabel: "Nome do grupo",
    namePlaceholder: "Ex.: Turno da noite",
    submitLabel: "Criar grupo",
    offlineAction: "criar o grupo",
    errorTitle: "Não foi possível criar o grupo",
    create: ({ name, participantIds }, context) => createGroup({ name, participantIds }, context),
  },
  [CREATE_KIND.CHANNEL]: {
    noun: "canal",
    optionLabel: "Canal",
    title: "Criar canal",
    subtitle:
      "Dê um nome ao canal, escolha os participantes e quem publica. Você fica como dono e sempre publica; os demais só leem.",
    nameLabel: "Nome do canal",
    namePlaceholder: "Ex.: Gerentes regionais",
    submitLabel: "Criar canal",
    offlineAction: "criar o canal",
    errorTitle: "Não foi possível criar o canal",
    create: (input, context) => createChannel(input, context),
  },
});

const KIND_OPTIONS = [CREATE_KIND.GROUP, CREATE_KIND.CHANNEL].map((key) => ({
  key,
  label: KIND_CONFIG[key].optionLabel,
}));

/**
 * Criar grupo ou canal (SPEC-022, histórias 3 e 4; CHAT 22.06 a 22.10 e
 * 22.29): nome, de 1 a 80 caracteres e sem os espaços das pontas, e
 * participantes pela busca de colegas ativos. Ao concluir, o grupo ou o canal
 * abre no lugar desta tela (cenários 3.1 e 4.1).
 *
 * A escolha entre grupo e canal só aparece com `chat.channels.create`, lida de
 * `getCurrentUserPermissions` (cenário 4.2, CHAT 22.06); sem ela, a tela cria
 * só grupos, e o servidor recusa o canal com 403. No canal, quem publica é
 * escolhido entre os participantes (`publisherIds`); vazio, só o dono publica.
 *
 * A falta de nome ou de participante aparece antes do envio; o servidor confere
 * de novo (`VALIDATION_ERROR`). Colegas recusados pelo 409
 * `CONVERSATION_USER_UNAVAILABLE` saem da seleção, com o aviso. Sem conexão, a
 * criação fica bloqueada até a conexão voltar (CHAT 22.29).
 */
export default function CreateConversationScreen() {
  const { can } = usePermissionsState();
  const canCreateChannel = can(PERMISSIONS.CHAT_CHANNELS_CREATE);
  const [chosenKind, setChosenKind] = useState(CREATE_KIND.GROUP);
  // Sem a permissão (ou enquanto ela carrega), só o grupo.
  const kind = canCreateChannel ? chosenKind : CREATE_KIND.GROUP;
  const config = KIND_CONFIG[kind];
  const isChannel = kind === CREATE_KIND.CHANNEL;
  const context = useServiceContext();
  const leave = useBackTo("/chat");
  const picker = useColleaguePicker(context);
  const [publisherIds, setPublisherIds] = useState([]);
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

  function togglePublisher(userId) {
    setPublisherIds((current) =>
      current.includes(userId) ? current.filter((id) => id !== userId) : [...current, userId],
    );
    if (errors.publishers) setErrors((current) => ({ ...current, publishers: undefined }));
  }

  function chooseKind(next) {
    setChosenKind(next);
    setErrors({});
    setNotice(null);
  }

  function retryAfterOffline() {
    setIsOfflineBlocked(false);
    setNotice(null);
    picker.results.reload();
  }

  async function submit() {
    if (isSubmitting || isBlocked) return;

    const formErrors = validateGroupForm({
      name,
      participantIds: picker.selectedIds,
      noun: config.noun,
    });
    setErrors(formErrors);
    setNotice(null);
    if (Object.keys(formErrors).length > 0) return;

    setIsSubmitting(true);

    try {
      const conversation = await config.create(
        {
          name: normalizeConversationName(name),
          participantIds: picker.selectedIds,
          // Sempre dentro dos participantes: quem saiu da seleção não publica.
          publisherIds: publishersWithin(publisherIds, picker.selectedIds),
        },
        context,
      );
      // A conversa criada toma o lugar da criação: voltar dela leva à lista.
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
          title: isChannel ? "Não é possível criar canais" : "Não é possível criar grupos",
          description: "Seu acesso ao Chat ainda não está ativo.",
        });
        return;
      case GROUP_FAILURE.FORBIDDEN:
        setNotice({
          title: "Não é possível criar canais",
          description: "Você não tem permissão para criar canais. Um grupo continua disponível.",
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
        if (field === "publisherIds") {
          setErrors({ publishers: "Confira quem publica: só participantes escolhidos podem publicar." });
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
        {canCreateChannel ? (
          <ChipGroup label="TIPO" onChange={chooseKind} options={KIND_OPTIONS} value={kind} />
        ) : null}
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
        {isChannel && picker.selected.length > 0 ? (
          <View style={styles.publishers}>
            <CheckboxGroup
              error={errors.publishers}
              label="QUEM PUBLICA"
              onToggle={togglePublisher}
              options={picker.selected.map((profile) => ({
                label: counterpartNameOf(profile),
                value: profile.id,
              }))}
              values={publishersWithin(publisherIds, picker.selectedIds)}
            />
            <Text style={styles.hint}>Você sempre publica. Quem não for marcado só lê.</Text>
          </View>
        ) : null}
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
  publishers: { gap: 8 },
  hint: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  inlineButton: { alignSelf: "center", borderRadius: 10 },
  submit: { borderRadius: 12 },
});
