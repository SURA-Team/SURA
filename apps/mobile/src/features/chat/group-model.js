import {
  CHAT_ERROR_CODES,
  CHAT_MAX_PAGE_SIZE,
  CHAT_RESTRICTED_PERMISSIONS,
  HISTORY_ACTION,
  PARTICIPANT_ROLE,
} from "@/services/chat/chat-types";
import {
  CONVERSATION_KIND,
  conversationKindOf,
  counterpartNameOf,
  dayLabelOf,
  describeColleague,
  formatLastActivity,
  LOAD_FAILURE,
  loadFailureOf,
} from "./conversation-presentation";

// Modelo das telas de grupo (SPEC-022, história 3): criar grupo, detalhe do
// grupo ou canal, adicionar participantes e escolher o novo dono antes de sair.
//
// O aplicativo só decide o que mostrar: as ações seguem `viewer`
// (`canManageParticipants`, `canLeave` e `role`) e as recusas do Serviço de
// Chat viram avisos. Quem pode gerenciar, quem pode sair e a sucessão do dono
// são regras do servidor (constituição, princípio VIII). Nada aqui é guardado
// no aparelho (DEC-017 q4).

/**
 * O que a tela "Criar grupo ou canal" cria. O canal manual só aparece com
 * `chat.channels.create` (cenário 4.2); o servidor também recusa sem ela (403).
 */
export const CREATE_KIND = Object.freeze({
  GROUP: "group",
  CHANNEL: "channel",
});

/** `ConversationName`: de 1 a 80 caracteres, sem espaços nas pontas. */
export const CONVERSATION_NAME_MAX_LENGTH = 80;
/** `ParticipantIds`: de 1 a 100 colegas por requisição. */
export const PARTICIPANTS_PER_REQUEST_MAX = CHAT_MAX_PAGE_SIZE;

/** O nome como vai ao servidor: sem os espaços das pontas. */
export function normalizeConversationName(name) {
  return typeof name === "string" ? name.trim() : "";
}

/**
 * Erros do formulário de criação antes do envio: `{ name?, participants? }`,
 * vazio quando pode enviar. O servidor confere de novo (`VALIDATION_ERROR`).
 * `noun` é "grupo" ou "canal".
 */
export function validateGroupForm({ name, participantIds = [], noun = "grupo" }) {
  const errors = {};
  const normalized = normalizeConversationName(name);

  // Textos do CHAT 22.08.
  if (!normalized) errors.name = `Informe o nome do ${noun}`;
  else if (normalized.length > CONVERSATION_NAME_MAX_LENGTH) {
    errors.name = `Use até ${CONVERSATION_NAME_MAX_LENGTH} caracteres.`;
  }

  if (participantIds.length === 0) errors.participants = "Escolha pelo menos um participante";
  else if (participantIds.length > PARTICIPANTS_PER_REQUEST_MAX) {
    errors.participants = `Escolha até ${PARTICIPANTS_PER_REQUEST_MAX} participantes por vez.`;
  }

  return errors;
}

/** Motivo de uma ação de grupo não ter dado certo. */
export const GROUP_FAILURE = Object.freeze({
  OFFLINE: "offline",
  NOT_FOUND: "not-found",
  USER_UNAVAILABLE: "user-unavailable",
  NOT_ALLOWED: "not-allowed",
  SUCCESSOR_REQUIRED: "successor-required",
  FORBIDDEN: "forbidden",
  RESTRICTED_PROFILE: "restricted-profile",
  VALIDATION: "validation",
  ERROR: "error",
});

/**
 * Motivo da recusa de `createGroup`, `createChannel`, `addConversationParticipants`,
 * `removeConversationParticipant` e `leaveConversation`, pelo `code` do
 * contrato (pesquisa, R9).
 */
export function groupFailureOf(error) {
  if (!error) return null;

  const loadFailure = loadFailureOf(error);
  if (loadFailure === LOAD_FAILURE.OFFLINE) return GROUP_FAILURE.OFFLINE;
  if (loadFailure === LOAD_FAILURE.NOT_FOUND) return GROUP_FAILURE.NOT_FOUND;

  switch (error.code) {
    case CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE:
      return GROUP_FAILURE.USER_UNAVAILABLE;
    case CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED:
      return GROUP_FAILURE.NOT_ALLOWED;
    case CHAT_ERROR_CODES.CONVERSATION_OWNER_SUCCESSOR_REQUIRED:
      return GROUP_FAILURE.SUCCESSOR_REQUIRED;
    case "VALIDATION_ERROR":
      return GROUP_FAILURE.VALIDATION;
    // Falta `chat.channels.create` ou `chat.channels.manage` (ADR-019), ou há uma
    // pessoa de perfil restrito entre os escolhidos (SPEC-023, ADR-064).
    case "FORBIDDEN":
      return error.details?.requiredPermission === CHAT_RESTRICTED_PERMISSIONS.CONTACT
        ? GROUP_FAILURE.RESTRICTED_PROFILE
        : GROUP_FAILURE.FORBIDDEN;
    default:
      return GROUP_FAILURE.ERROR;
  }
}

/** `details.unavailableUserIds` do 409 `CONVERSATION_USER_UNAVAILABLE`. */
export function unavailableUserIdsOf(error) {
  const ids = error?.details?.unavailableUserIds;

  return Array.isArray(ids) ? ids.map(String) : [];
}

/** Campo recusado pelo `VALIDATION_ERROR` (`details.field`), quando informado. */
export function validationFieldOf(error) {
  return typeof error?.details?.field === "string" ? error.details.field : null;
}

/** "Ana", "Ana e Bruno", "Ana, Bruno e Carla". */
export function joinNames(names) {
  const list = names.filter(Boolean);
  if (list.length <= 1) return list[0] ?? "";

  return `${list.slice(0, -1).join(", ")} e ${list[list.length - 1]}`;
}

/**
 * Aviso dos colegas recusados. `names` são os nomes dos que saíram da seleção;
 * vazio quando o 409 não informa `unavailableUserIds` ou não traz nenhum dos
 * escolhidos, e aí o aviso não diz que alguém foi retirado.
 */
export function unavailableNoticeOf(names) {
  if (names.length === 0) {
    return {
      title: "Colegas indisponíveis",
      description:
        "Alguns colegas não estão disponíveis para o Chat; o cadastro pode ter sido inativado. Confira os participantes e tente de novo.",
    };
  }

  const known = names.filter(Boolean);
  const isSingle = known.length === 1;
  const subject = known.length > 0 ? joinNames(known) : "Alguns colegas";

  return {
    title: isSingle ? "Colega indisponível" : "Colegas indisponíveis",
    description: `${subject} ${isSingle ? "não está disponível" : "não estão disponíveis"} para o Chat; o cadastro pode ter sido inativado. Retiramos da seleção: confira os participantes e tente de novo.`,
  };
}

/** Aviso de sem conexão, que bloqueia a ação até a conexão voltar (CHAT 22.21 e 22.29). */
export function offlineNoticeOf(action = "concluir a ação") {
  return {
    title: "Sem conexão",
    description: `Não é possível ${action} sem internet. Tente de novo quando a conexão voltar.`,
  };
}

/** Palavras da conversa: "grupo" ou "canal", para os textos das ações. */
export function conversationNounOf(conversation) {
  return conversationKindOf(conversation) === CONVERSATION_KIND.GROUP ? "grupo" : "canal";
}

/**
 * Ações do detalhe pela resposta do servidor (`viewer`): adicionar e remover só
 * com `canManageParticipants` (cenário 3.4), sair só com `canLeave` (no canal
 * geral e no da propriedade, a opção não existe).
 */
export function groupActionsOf(conversation) {
  const viewer = conversation?.viewer ?? {};

  return {
    canAdd: Boolean(viewer.canManageParticipants),
    canLeave: Boolean(viewer.canLeave),
  };
}

/** Se o participante é a pessoa autenticada. */
export function isViewerParticipant(participant, viewerId) {
  return Boolean(viewerId) && participant?.profile?.id === String(viewerId);
}

/**
 * Remover aparece só para quem gerencia, e nunca para o dono nem para a
 * própria pessoa: o servidor recusa os dois (409).
 */
export function canRemoveParticipant(conversation, participant, viewerId) {
  return (
    Boolean(conversation?.viewer?.canManageParticipants) &&
    participant?.role !== PARTICIPANT_ROLE.OWNER &&
    !isViewerParticipant(participant, viewerId)
  );
}

/**
 * O dono escolhe o novo dono antes de sair enquanto houver outros
 * participantes (cenário 3.6). O último participante sai sem escolher.
 */
export function mustChooseSuccessor(conversation) {
  return (
    conversation?.viewer?.role === PARTICIPANT_ROLE.OWNER &&
    typeof conversation?.participantsCount === "number" &&
    conversation.participantsCount > 1
  );
}

/** Quem pode ser o novo dono: os participantes vigentes, menos quem sai. */
export function successorCandidatesOf(participants, viewerId) {
  return participants.filter((participant) => !isViewerParticipant(participant, viewerId));
}

/**
 * O que a linha do participante mostra: nome, com "(você)" para a própria
 * pessoa e "(inativo)" quando for o caso, cargo e propriedade, foto e se é o
 * dono. Nunca telefone nem e-mail (DEC-003 q3).
 */
export function describeParticipant(participant, viewerId) {
  const colleague = describeColleague(participant?.profile);
  const isViewer = isViewerParticipant(participant, viewerId);

  return {
    ...colleague,
    // A própria pessoa aparece como "Você" (CHAT 22.11 a 22.13).
    name: isViewer ? "Você" : colleague.name,
    isOwner: participant?.role === PARTICIPANT_ROLE.OWNER,
  };
}

/** Quem fez a ação: "Você" para a própria pessoa, o nome para os demais. */
function actorNameOf(profile, viewerId) {
  if (!profile) return "Alguém";
  if (viewerId && String(profile.id) === String(viewerId)) return "Você";

  return counterpartNameOf(profile);
}

/**
 * Avisos do histórico na conversa, do mais antigo ao mais recente, como as
 * mensagens: a criação ("Você criou o grupo “Turno da noite”", CHAT 22.10), os
 * adicionados pela mesma pessoa no mesmo momento num aviso só ("Você adicionou
 * Ana, Bruno e Carla") e quem saiu (cenário 3.5, CHAT 22.28). Cada aviso leva
 * `{ id, icon, text, time, day }`, com `day` para a divisão de data. Os
 * demais itens do histórico e a mistura com as mensagens ficam com a SPEC-026
 * (pesquisa, R11).
 */
export function historyNoticesOf(items, conversation, now = new Date(), viewerId) {
  const noun = conversationNounOf(conversation);
  const notices = [];

  for (const item of [...(items ?? [])].reverse()) {
    const time = formatLastActivity(item.occurredAt, now);
    const day = dayLabelOf(item.occurredAt, now);

    if (item.action === HISTORY_ACTION.CONVERSATION_CREATED) {
      const name = conversation?.name?.trim();
      notices.push({
        id: item.id,
        icon: "users",
        text: `${actorNameOf(item.actor, viewerId)} criou o ${noun}${name ? ` “${name}”` : ""}`,
        time,
        day,
        occurredAt: item.occurredAt,
      });
    } else if (item.action === HISTORY_ACTION.PARTICIPANT_ADDED) {
      const previous = notices[notices.length - 1];
      // SPEC-026 (CHAT 26.07): "Carlos Pereira adicionou você ao grupo".
      const isViewerSubject = Boolean(viewerId) && String(item.subject?.id) === String(viewerId);
      const subject = isViewerSubject ? "você" : item.subject ? counterpartNameOf(item.subject) : null;

      if (
        previous?.kind === HISTORY_ACTION.PARTICIPANT_ADDED &&
        previous.actorId === item.actor?.id &&
        previous.occurredAt === item.occurredAt
      ) {
        if (subject) previous.subjects.push(subject);
        previous.text = `${previous.actorName} adicionou ${joinNames(previous.subjects)}`;
      } else {
        const actorName = actorNameOf(item.actor, viewerId);
        const subjects = subject ? [subject] : [];
        notices.push({
          id: item.id,
          icon: "user-plus",
          text: isViewerSubject
            ? `${actorName} adicionou você ao ${noun}`
            : `${actorName} adicionou ${subjects.length > 0 ? joinNames(subjects) : "participantes"}`,
          time,
          day,
          kind: HISTORY_ACTION.PARTICIPANT_ADDED,
          actorId: item.actor?.id,
          actorName,
          occurredAt: item.occurredAt,
          subjects,
        });
      }
    } else if (item.action === HISTORY_ACTION.PARTICIPANT_LEFT) {
      const name = item.subject ? counterpartNameOf(item.subject) : "Um participante";
      notices.push({
        id: item.id,
        icon: "logout",
        text: `${name} saiu do ${noun}`,
        time,
        day,
        occurredAt: item.occurredAt,
      });
    }
  }

  return notices.map(({ id, icon, text, time, day, occurredAt }) => ({
    id,
    icon,
    text,
    time,
    day,
    occurredAt,
  }));
}

/**
 * `publisherIds` do canal sempre dentro dos participantes escolhidos, na ordem
 * da escolha: quem saiu da seleção deixa de publicar.
 */
export function publishersWithin(publisherIds, participantIds) {
  const chosen = new Set(publisherIds);

  return participantIds.filter((id) => chosen.has(id));
}

/** Se a conversa é um canal manual, o único em que se libera quem publica. */
export function isManualChannel(conversation) {
  return conversationKindOf(conversation) === CONVERSATION_KIND.MANUAL_CHANNEL;
}

/**
 * No canal manual, se o participante publica ou só lê (CHAT 22.13), pelo
 * `canPublish` do servidor; `null` nos demais tipos de conversa.
 */
export function publicationLabelOf(conversation, participant) {
  if (!isManualChannel(conversation)) return null;

  return participant?.canPublish ? "Publica" : "Só lê";
}

/**
 * Liberar ou retirar a publicação aparece só no canal manual, para quem o
 * gerencia (o dono ou `chat.channels.manage`, pelo `viewer.canManageParticipants`),
 * e nunca para o dono, que sempre publica: o servidor recusa (409).
 */
export function canTogglePublication(conversation, participant) {
  return (
    isManualChannel(conversation) &&
    Boolean(conversation?.viewer?.canManageParticipants) &&
    participant?.role !== PARTICIPANT_ROLE.OWNER
  );
}

/** Se a conversa tem histórico de participantes a mostrar: grupos e canais manuais. */
export function hasParticipantHistory(conversation) {
  const kind = conversationKindOf(conversation);

  return kind === CONVERSATION_KIND.GROUP || kind === CONVERSATION_KIND.MANUAL_CHANNEL;
}
