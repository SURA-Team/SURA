import { router, useLocalSearchParams } from "expo-router";
import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Avatar from "@/components/ui/Avatar";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice from "@/components/ui/InlineNotice";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import ToggleSwitch from "@/components/ui/ToggleSwitch";
import {
  ActionBar,
  ListCard,
  OfflineBanner,
  rowDivider,
  SectionLabel,
} from "@/features/chat/components/ChatParts";
import { ColleagueResults, SelectedColleagues } from "@/features/chat/components/ColleaguePicker";
import { counterpartNameOf, LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import {
  CONVERSATION_NAME_MAX_LENGTH,
  CREATE_KIND,
  GROUP_FAILURE,
  groupFailureOf,
  normalizeConversationName,
  publishersWithin,
  unavailableNoticeOf,
  unavailableUserIdsOf,
  validateGroupForm,
  validationFieldOf,
} from "@/features/chat/group-model";
import { RESTRICTED_PARTICIPANTS_CAPTION } from "@/features/chat/request-model";
import useColleaguePicker from "@/features/chat/useColleaguePicker";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { createChannel, createGroup } from "@/services/chat/chat-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants } from "@/theme";

// Textos e operação de cada tipo (CHAT 22.07 e 22.09). A fachada é lida a cada
// envio, e não guardada na carga do módulo.
const KIND_CONFIG = Object.freeze({
  [CREATE_KIND.GROUP]: {
    noun: "grupo",
    title: "Novo grupo",
    subtitle: "Você será o dono do grupo e poderá adicionar e remover participantes.",
    nameLabel: "Nome do grupo",
    namePlaceholder: "Ex.: Recepção — Turno da noite",
    submitLabel: "Criar grupo",
    errorTitle: "Não foi possível criar o grupo",
    create: ({ name, participantIds }, context) => createGroup({ name, participantIds }, context),
  },
  [CREATE_KIND.CHANNEL]: {
    noun: "canal",
    title: "Novo canal",
    // "ler as mensagens" até a SPEC-030 trazer as reações (DEC-026 q7).
    subtitle: "Só publica no canal quem você liberar. Os demais leem as mensagens.",
    nameLabel: "Nome do canal",
    namePlaceholder: "Ex.: Gerentes regionais",
    submitLabel: "Criar canal",
    errorTitle: "Não foi possível criar o canal",
    create: (input, context) => createChannel(input, context),
  },
});

/** Linha de "Quem pode publicar" (CHAT 22.09): avatar, nome, apoio e o interruptor. */
function PublisherRow({ name, detail, value, onChange, locked = false, isLast = false }) {
  return (
    <View style={[styles.publisherRow, !isLast && rowDivider]}>
      <Avatar colored name={name} size={48} />
      <View style={styles.publisherTexts}>
        <Text numberOfLines={1} style={styles.publisherName}>
          {name}
        </Text>
        {detail ? (
          <Text numberOfLines={2} style={styles.publisherDetail}>
            {detail}
          </Text>
        ) : null}
      </View>
      <ToggleSwitch
        accessibilityLabel={`${name} pode publicar`}
        disabled={locked}
        label={value ? "Pode publicar" : "Só lê"}
        onChange={onChange}
        trackWidth={46}
        value={value}
      />
    </View>
  );
}

/**
 * Criar grupo ou canal (SPEC-022, histórias 3 e 4; CHAT 22.07 a 22.10 e
 * 22.29), aberta pelas opções "Novo grupo" e "Novo canal" da nova conversa:
 * nome, de 1 a 80 caracteres e sem os espaços das pontas, e participantes pela
 * busca de colegas ativos. Ao concluir, o grupo ou o canal abre no lugar desta
 * tela, com o aviso de que foi criado (cenários 3.1 e 4.1).
 *
 * O canal (`?kind=channel`) só é criado com `chat.channels.create`, lida de
 * `getCurrentUserPermissions` (cenário 4.2, CHAT 22.06); sem ela, a tela cria o
 * grupo, e o servidor recusa o canal com 403. Enquanto as permissões carregam,
 * o canal pedido não é criado como grupo: "Criar" espera. No canal, quem publica é ligado
 * entre os participantes (`publisherIds`); quem cria sempre publica.
 *
 * A falta de nome ou de participante aparece antes do envio; o servidor confere
 * de novo (`VALIDATION_ERROR`). Colegas recusados pelo 409
 * `CONVERSATION_USER_UNAVAILABLE` saem da seleção, com o aviso. Sem conexão, o
 * formulário continua preenchível, mas a criação fica bloqueada até a conexão
 * voltar (CHAT 22.29).
 */
export default function CreateConversationScreen() {
  const { kind: kindParam } = useLocalSearchParams();
  const { can, isLoading: isLoadingPermissions } = usePermissionsState();
  const canCreateChannel = can(PERMISSIONS.CHAT_CHANNELS_CREATE);
  const wantsChannel = (Array.isArray(kindParam) ? kindParam[0] : kindParam) === CREATE_KIND.CHANNEL;
  // Sem a permissão, só o grupo. Enquanto ela carrega, a criação do canal pedido espera.
  const kind = wantsChannel && canCreateChannel ? CREATE_KIND.CHANNEL : CREATE_KIND.GROUP;
  const isWaitingPermissions = wantsChannel && isLoadingPermissions;
  const config = KIND_CONFIG[kind];
  const isChannel = kind === CREATE_KIND.CHANNEL;
  const context = useServiceContext();
  const leave = useBackTo("/chat/new");
  const picker = useColleaguePicker(context);
  const [publisherIds, setPublisherIds] = useState([]);
  const [name, setName] = useState("");
  const [errors, setErrors] = useState({});
  const [notice, setNotice] = useState(null);
  const [isProbingConnection, setIsProbingConnection] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Sem conexão quando a busca não chega ao servidor. Depois de uma criação que
  // não chegou, a busca é refeita: enquanto ela não responde, a criação espera.
  // Uma busca nova, digitada depois, já não é essa sondagem e não bloqueia.
  const isSearchOffline = loadFailureOf(picker.results.error) === LOAD_FAILURE.OFFLINE;
  const isBlocked = isSearchOffline || (isProbingConnection && picker.results.isLoading);
  const hasFormErrors = Boolean(errors.name || errors.participants || errors.publishers);

  function handleSearchChange(value) {
    setIsProbingConnection(false);
    picker.setSearch(value);
  }

  function handleNameChange(value) {
    setName(value);
    if (errors.name) setErrors((current) => ({ ...current, name: undefined }));
  }

  function handleToggle(profile) {
    picker.toggle(profile);
    if (errors.participants) setErrors((current) => ({ ...current, participants: undefined }));
  }

  function setPublisher(userId, canPublish) {
    setPublisherIds((current) =>
      canPublish ? [...current.filter((id) => id !== userId), userId] : current.filter((id) => id !== userId),
    );
    if (errors.publishers) setErrors((current) => ({ ...current, publishers: undefined }));
  }

  async function submit() {
    if (isSubmitting || isBlocked || isWaitingPermissions) return;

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
      router.dismissTo("/chat");
      router.push(`/chat/${encodeURIComponent(conversation.id)}?created=${kind}`);
    } catch (caught) {
      setIsSubmitting(false);
      handleFailure(caught);
    }
  }

  function handleFailure(caught) {
    switch (groupFailureOf(caught)) {
      case GROUP_FAILURE.OFFLINE:
        setIsProbingConnection(true);
        picker.results.reload();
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
      case GROUP_FAILURE.RESTRICTED_PROFILE:
        setNotice({ title: config.errorTitle, description: RESTRICTED_PARTICIPANTS_CAPTION });
        picker.results.reload();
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

  const activePublishers = publishersWithin(publisherIds, picker.selectedIds);

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        {isBlocked ? (
          <OfflineBanner
            message={`Sem conexão. Você pode preencher o ${config.noun}, mas a criação fica bloqueada até a conexão voltar.`}
          />
        ) : null}
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar à nova conversa"
          onBack={leave}
          subtitle={config.subtitle}
          title={config.title}
        />
        {hasFormErrors ? (
          <InlineNotice message={`Revise os campos destacados para criar o ${config.noun}.`} />
        ) : null}
        {notice ? (
          <InlineAlert description={notice.description} title={notice.title} tone={ALERT_TONES.DANGER} />
        ) : null}
        <View style={styles.formCard}>
          <TextField
            appearance={FIELD_APPEARANCES.FRAME}
            autoCapitalize="sentences"
            editable={!isSubmitting}
            error={errors.name}
            highlightOnFocus
            label={config.nameLabel.toUpperCase()}
            maxLength={CONVERSATION_NAME_MAX_LENGTH}
            onChangeText={handleNameChange}
            placeholder={config.namePlaceholder}
            value={name}
          />
          <SelectedColleagues
            disabled={isSubmitting}
            error={errors.participants}
            picker={{ ...picker, toggle: handleToggle, setSearch: handleSearchChange }}
          />
        </View>
        {/* Logo abaixo dos selecionados, antes da lista de colegas (CHAT 22.09). */}
        {isChannel ? (
          <View style={styles.publishers}>
            <SectionLabel>QUEM PODE PUBLICAR</SectionLabel>
            <ListCard accessibilityLabel="Quem pode publicar">
              <PublisherRow
                detail="Gerencia o canal"
                isLast={picker.selected.length === 0}
                locked
                name="Você"
                value
              />
              {picker.selected.map((profile, index) => (
                <PublisherRow
                  detail={[profile.jobTitle?.name, profile.property?.name].filter(Boolean).join(" · ")}
                  isLast={index === picker.selected.length - 1}
                  key={profile.id}
                  name={counterpartNameOf(profile)}
                  onChange={(canPublish) => setPublisher(profile.id, canPublish)}
                  value={activePublishers.includes(profile.id)}
                />
              ))}
            </ListCard>
            {errors.publishers ? <InlineNotice message={errors.publishers} /> : null}
          </View>
        ) : null}
        <ColleagueResults disabled={isSubmitting} picker={{ ...picker, toggle: handleToggle, setSearch: handleSearchChange }} />
      </KeyboardAwareScrollView>
      <ActionBar
        action={{
          disabled: isBlocked || isWaitingPermissions,
          label: config.submitLabel,
          loading: isSubmitting,
          loadingLabel: "Criando…",
          onPress: submit,
        }}
        caption={isBlocked ? `Criar ${config.noun} fica disponível quando a conexão voltar.` : null}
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
  formCard: {
    gap: 16,
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  publishers: { gap: 12 },
  publisherRow: { minHeight: 72, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  publisherTexts: { flex: 1, minWidth: 0, gap: 2 },
  publisherName: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  publisherDetail: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
