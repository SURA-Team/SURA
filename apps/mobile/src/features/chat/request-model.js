import { PROPERTY_TYPE, PUBLISH_RESTRICTION, REQUEST_FOLDER, REQUEST_STATUS } from "@/services/chat/chat-types";
import { DETAIL_SEPARATOR, firstNameOf, formatCount } from "./conversation-presentation";

// Textos e escolhas de exibição de Solicitações e do perfil restrito (SPEC-023;
// CHAT 23.01 a 23.21). Os textos são os dos frames. As regras ficam no Serviço
// de Chat: a tela só lê `viewer.requestStatus`, `viewer.publishRestriction`,
// `viewer.canAuthorizeContinuation` e `contactRestricted` (princípio VIII).

/** Abas do Chat: "Conversas" e "Solicitações" (CHAT 23.01 e 23.02). */
export const CHAT_TAB = Object.freeze({ CONVERSATIONS: "conversations", REQUESTS: "requests" });

/** Filtro de Solicitações: "Todas", "Sede" e "Hotel" (CHAT 23.02). */
export const REQUEST_FILTERS = Object.freeze([
  { value: null, label: "Todas" },
  { value: PROPERTY_TYPE.HEADQUARTERS, label: "Sede" },
  { value: PROPERTY_TYPE.HOTEL, label: "Hotel" },
]);

/** "3 solicitações de conversa" (CHAT 23.01). */
export function requestCountTitleOf(count) {
  return `${formatCount(count)} ${count === 1 ? "solicitação" : "solicitações"} de conversa`;
}

/** "Roberto Lima, Patrícia Gomes e mais 1" (CHAT 23.01): até dois nomes. */
export function requestSendersSummaryOf(items, total) {
  const names = (items ?? []).slice(0, 2).map((item) => item.sender?.name?.trim()).filter(Boolean);
  const rest = Math.max((total ?? names.length) - names.length, 0);

  if (names.length === 0) return "";
  if (rest === 0) return names.length === 2 ? `${names[0]} e ${names[1]}` : names[0];

  return `${names.join(", ")} e mais ${formatCount(rest)}`;
}

const FROM_TYPE = Object.freeze({
  [PROPERTY_TYPE.HEADQUARTERS]: "da Sede",
  [PROPERTY_TYPE.HOTEL]: "de hotéis",
});

/**
 * "1 solicitação de pessoas de hotéis" (CHAT 23.05): a contagem com o filtro
 * aplicado. Sem filtro, nada: o frame só desenha a contagem filtrada.
 */
export function filteredCountCaptionOf(count, propertyType) {
  const from = FROM_TYPE[propertyType];
  if (!from) return null;

  return `${formatCount(count)} ${count === 1 ? "solicitação" : "solicitações"} de pessoas ${from}`;
}

const FROM_TYPE_SHORT = Object.freeze({
  [PROPERTY_TYPE.HEADQUARTERS]: "vindas da Sede",
  [PROPERTY_TYPE.HOTEL]: "vindas de hotéis",
});

/** "Não há solicitações de “Rob” vindas da Sede." (CHAT 23.06). */
export function noResultsDescriptionOf(search, propertyType) {
  const parts = ["Não há solicitações"];
  const term = String(search ?? "").trim();

  if (term) parts.push(`de “${term}”`);
  if (FROM_TYPE_SHORT[propertyType]) parts.push(FROM_TYPE_SHORT[propertyType]);

  return `${parts.join(" ")}.`;
}

/** Estado vazio de cada pasta (CHAT 23.04 e 23.12). */
export function emptyFolderOf(folder) {
  return folder === REQUEST_FOLDER.ARCHIVED
    ? {
        icon: "archive",
        title: "Nenhuma solicitação arquivada",
        description: "Quando você arquivar uma solicitação, ela fica guardada aqui, sem avisos.",
      }
    : {
        icon: "inbox",
        title: "Nenhuma solicitação",
        description:
          "Quando alguém com quem você ainda não conversou enviar uma mensagem, ela aparece aqui.",
      };
}

/** Texto de cada pasta acima da busca (CHAT 23.02 e 23.11). */
export const INBOX_HINT = "Conversas novas chegam aqui primeiro. Aceite para movê-las para Conversas.";
export const ARCHIVED_HINT = "Mensagens de quem está aqui não geram aviso. Você ainda pode aceitar ou excluir.";

/** Sem internet em Solicitações (CHAT 23.20). */
export const REQUESTS_OFFLINE_NOTICE =
  "Sem internet. Aceitar, arquivar e excluir voltam quando a internet voltar.";

/** Cargo e propriedade de quem enviou (CHAT 23.02). */
export function senderDetailOf(sender) {
  return [sender?.jobTitle?.name, sender?.property?.name].filter(Boolean).join(DETAIL_SEPARATOR);
}

/** O começo da primeira mensagem entre aspas (CHAT 23.02). */
export function excerptOf(request) {
  const text = String(request?.excerpt ?? "").trim();

  return text ? `“${text}”` : "";
}

// --- Solicitação aberta (CHAT 23.07 a 23.10 e 23.13) -----------------------------

/** Se a conversa aberta está em Solicitações para quem a vê. */
export function isRequest(conversation) {
  return Boolean(conversation?.viewer?.requestStatus);
}

/**
 * Ações da solicitação aberta. Em Arquivadas, "Você ainda pode aceitar ou
 * excluir" (CHAT 23.11). Com quem enviou inativado, só excluir (CHAT 23.13).
 */
export function requestActionsOf(conversation) {
  const status = conversation?.viewer?.requestStatus;
  if (!status) return null;

  if (conversation.readOnly) return { canAccept: false, canArchive: false, canDelete: true };

  return {
    canAccept: true,
    canArchive: status !== REQUEST_STATUS.ARCHIVED,
    canDelete: status !== REQUEST_STATUS.DELETED,
  };
}

/** "Roberto ainda não conversou com você. …" (CHAT 23.07). */
export function requestIntroOf(conversation) {
  const firstName = firstNameOf(conversation?.counterpart?.name) || "Esta pessoa";

  return `${firstName} ainda não conversou com você. Ao aceitar, a conversa vai para Conversas e ele passa a ver quando você leu.`;
}

/** Confirmação antes de excluir (CHAT 23.08). */
export function deleteConfirmationOf(conversation) {
  const name = conversation?.counterpart?.name?.trim() || "este colega";
  const firstName = firstNameOf(name) || name;

  return {
    title: `Excluir a solicitação de ${name}?`,
    description: `A conversa sai da sua caixa e ${firstName} não é avisado. Se ele escrever de novo, ela volta para Solicitações.`,
  };
}

/** Confirmação antes de arquivar (CHAT 23.09). */
export function archiveConfirmationOf(conversation) {
  const name = conversation?.counterpart?.name?.trim() || "este colega";

  return {
    title: `Arquivar a solicitação de ${name}?`,
    description: "As próximas mensagens dele vão direto para Arquivadas, sem aviso. Você pode aceitar depois.",
  };
}

export const ACCEPTED_NOTICE = "Conversa aceita e movida para Conversas.";

/** Quem enviou foi inativado (CHAT 23.13). */
export function inactiveSenderNoticeOf(conversation) {
  const name = conversation?.counterpart?.name?.trim() || "Este colega";

  return `${name} foi inativado. Não é possível responder.`;
}

export const INACTIVE_SENDER_LOCK = "Não é possível aceitar nem responder a um colaborador inativado.";

// --- Perfil restrito (CHAT 23.14 a 23.19) ----------------------------------------

/** Etiqueta da pessoa restrita na busca de colegas (CHAT 23.14). */
export const RESTRICTED_CONTACT_TAG = "Contato pela liderança";

/** Complemento do cargo no cabeçalho da pessoa restrita (CHAT 23.15 e 23.16). */
export const RESTRICTED_SUBTITLE = "Recebe mensagens pela liderança";

/** Se a conversa está fechada para quem a vê pelo perfil restrito do colega. */
export function isRestrictedCounterpart(conversation) {
  return conversation?.viewer?.publishRestriction === PUBLISH_RESTRICTION.RESTRICTED_COUNTERPART;
}

/** Cartão de quem não pode iniciar conversa com a pessoa restrita (CHAT 23.15). */
export function restrictedContactCardOf(profile) {
  const firstName = firstNameOf(profile?.name) || "esta pessoa";

  return {
    title: `Para falar com a ${firstName}, fale com sua liderança`,
    description: `Para assuntos de RH, fale com o seu gerente. Ele leva o assunto até a ${firstName}.`,
  };
}

export const RESTRICTED_CONTACT_LOCK = "Você não pode iniciar conversa com esta pessoa.";

/** Conversa que ficou só leitura, do lado de quem não tem a permissão (CHAT 23.16). */
export function restrictedReadOnlyOf(conversation) {
  const firstName = firstNameOf(conversation?.counterpart?.name) || "A pessoa";

  return {
    notice: `${firstName} passou a receber mensagens só da liderança.`,
    lock: `Esta conversa ficou só leitura. Você vê o histórico e volta a escrever se a ${firstName} autorizar.`,
  };
}

/** Do lado da pessoa restrita, antes de autorizar (CHAT 23.17). */
export function authorizeContinuationOf(conversation) {
  const firstName = firstNameOf(conversation?.counterpart?.name) || "Esta pessoa";

  return {
    notice: "Agora você só recebe mensagens da liderança.",
    banner: `${firstName} não pode mais escrever nesta conversa. Se você mandar uma mensagem, ele volta a poder escrever.`,
    action: "Autorizar continuação",
  };
}

/** Depois de autorizar (CHAT 23.18). */
export function continuationAuthorizedOf(conversation) {
  const firstName = firstNameOf(conversation?.counterpart?.name) || "O colega";

  return {
    notice: `Você autorizou ${firstName} a continuar esta conversa.`,
    toast: `Continuação autorizada. ${firstName} já pode escrever.`,
  };
}

/** Abaixo da escolha de participantes do grupo e do canal manual (CHAT 23.19; ADR-064). */
export const RESTRICTED_PARTICIPANTS_CAPTION =
  "Algumas pessoas só podem ser adicionadas a grupos e canais por quem tem permissão da liderança.";
