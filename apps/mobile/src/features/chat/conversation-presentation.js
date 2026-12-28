import { CHANNEL_KIND, CONVERSATION_TYPE } from "@/services/chat/chat-types";
import { MESSAGE_KIND } from "@/services/chat/message-change-types";
import { STICKER_PREVIEW_TEXT } from "./sticker-model";

// Modelo de apresentação das conversas (SPEC-022, história 2): como cada tipo
// de conversa aparece na lista e na tela da conversa, e o que a tela mostra a
// partir de `viewer` e `readOnly`.
//
// O aplicativo só decide o que mostrar: quem publica, quem participa e quando a
// conversa fica só leitura são regras do Serviço de Chat (constituição,
// princípio VIII). Nada aqui é guardado no aparelho (DEC-017 q4).

/** Tipo de conversa como o colaborador o reconhece na lista. */
export const CONVERSATION_KIND = Object.freeze({
  GENERAL_CHANNEL: "general-channel",
  PROPERTY_CHANNEL: "property-channel",
  MANUAL_CHANNEL: "manual-channel",
  DIRECT: "direct",
  GROUP: "group",
});

// `typeLabel` vai para o leitor de tela; `badge` é a etiqueta ao lado do nome
// (CHAT 22.01). A conversa 1 pra 1 não leva etiqueta: a foto do colega já a
// identifica.
const KIND_PRESENTATION = Object.freeze({
  [CONVERSATION_KIND.GENERAL_CHANNEL]: { typeLabel: "Canal geral", badge: "Canal", icon: "megaphone" },
  [CONVERSATION_KIND.PROPERTY_CHANNEL]: {
    typeLabel: "Canal da propriedade",
    badge: "Canal",
    icon: "building",
  },
  [CONVERSATION_KIND.MANUAL_CHANNEL]: { typeLabel: "Canal", badge: "Canal", icon: "hash" },
  [CONVERSATION_KIND.DIRECT]: { typeLabel: "Conversa 1 pra 1", badge: null, icon: "thread" },
  [CONVERSATION_KIND.GROUP]: { typeLabel: "Grupo", badge: "Grupo", icon: "users" },
});

/** Nome do canal geral nos frames CHAT 22.01, 22.14 e 22.18. */
export const GENERAL_CHANNEL_NAME = "Rede Andrade — Geral";

/** Separador das informações de uma linha: "Recepcionista · Hotel Batel". */
export const DETAIL_SEPARATOR = " · ";

/** Sufixo do colega inativado (DEC-007 q2). */
export const INACTIVE_SUFFIX = "(inativo)";

/** Tipo de conversa a partir de `type` e `channelKind` do contrato. */
export function conversationKindOf(conversation) {
  if (conversation?.type === CONVERSATION_TYPE.DIRECT) return CONVERSATION_KIND.DIRECT;
  if (conversation?.type === CONVERSATION_TYPE.GROUP) return CONVERSATION_KIND.GROUP;

  if (conversation?.channelKind === CHANNEL_KIND.GENERAL) return CONVERSATION_KIND.GENERAL_CHANNEL;
  if (conversation?.channelKind === CHANNEL_KIND.PROPERTY) return CONVERSATION_KIND.PROPERTY_CHANNEL;

  return CONVERSATION_KIND.MANUAL_CHANNEL;
}

/** Nome do colega, com "(inativo)" quando o cadastro foi inativado. */
export function counterpartNameOf(counterpart) {
  const name = counterpart?.name?.trim() || "Colega";

  return counterpart?.status === "inactive" ? `${name} ${INACTIVE_SUFFIX}` : name;
}

function titleOf(conversation, kind) {
  switch (kind) {
    case CONVERSATION_KIND.GENERAL_CHANNEL:
      return GENERAL_CHANNEL_NAME;
    case CONVERSATION_KIND.PROPERTY_CHANNEL:
      // O nome some quando Estrutura Organizacional não responde (`PropertyRef`).
      return conversation.property?.name?.trim() || "Canal da propriedade";
    case CONVERSATION_KIND.DIRECT:
      return counterpartNameOf(conversation.counterpart);
    default:
      return conversation.name?.trim() || KIND_PRESENTATION[kind].typeLabel;
  }
}

/** Cargo e propriedade do colega, nunca telefone nem e-mail (DEC-003 q3). */
function counterpartDetailOf(counterpart) {
  return [counterpart?.jobTitle?.name, counterpart?.property?.name].filter(Boolean).join(DETAIL_SEPARATOR);
}

/**
 * O que a busca de colegas mostra de um `ChatProfile` (cenário 1.1): o nome,
 * com "(inativo)" quando for o caso, o cargo e a propriedade e a foto. Lê só
 * esses campos: telefone e e-mail nunca aparecem, mesmo que viessem na
 * resposta (DEC-003 q3).
 */
export function describeColleague(profile) {
  return {
    name: counterpartNameOf(profile),
    detail: counterpartDetailOf(profile),
    avatar: { name: profile?.name ?? "", uri: profile?.photoUrl },
  };
}

/** Texto do leitor de tela da linha do colega: nome, cargo e propriedade. */
export function colleagueAccessibilityLabel(profile) {
  const { name, detail } = describeColleague(profile);

  return [name, detail].filter(Boolean).join(", ");
}

/**
 * O que a linha da lista e o cabeçalho da conversa mostram:
 * `{ kind, title, typeLabel, badge, icon, detail, avatar }`.
 *
 * `avatar` só existe na conversa 1 pra 1: `{ name, uri }` do colega. Os demais
 * tipos mostram o ícone do tipo.
 */
export function describeConversation(conversation) {
  const kind = conversationKindOf(conversation);
  const { typeLabel, badge, icon } = KIND_PRESENTATION[kind];
  const isDirect = kind === CONVERSATION_KIND.DIRECT;

  return {
    kind,
    title: titleOf(conversation, kind),
    typeLabel,
    badge,
    icon,
    detail: isDirect ? counterpartDetailOf(conversation.counterpart) : "",
    avatar: isDirect
      ? { name: conversation.counterpart?.name ?? "", uri: conversation.counterpart?.photoUrl }
      : null,
  };
}

/** Texto do leitor de tela da linha: nome, tipo e, se houver, só leitura. */
export function conversationAccessibilityLabel(conversation) {
  const { title, typeLabel } = describeConversation(conversation);

  return [title, typeLabel, conversation?.readOnly ? "só leitura" : null].filter(Boolean).join(", ");
}

/** "1.248": número com o separador de milhar, sem depender do `Intl`. */
export function formatCount(count) {
  return String(Math.trunc(count)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}

/**
 * Quantidade de participantes: "5 participantes", "1.248 participantes".
 * Vazio quando o contrato não traz `participantsCount`.
 */
export function participantsLabelOf(conversation) {
  const count = conversation?.participantsCount;
  if (typeof count !== "number") return "";

  return count === 1 ? "1 participante" : `${formatCount(count)} participantes`;
}

function isInactiveCounterpart(conversation) {
  return conversation?.counterpart?.status === "inactive";
}

/**
 * Segunda linha da conversa na lista (CHAT 22.01 e 22.03). A prévia da última
 * mensagem é da SPEC-024; até lá, a linha diz o que a conversa é: o cargo e a
 * propriedade do colega, "Canal da sua propriedade" ou os participantes.
 */
export function listSubtitleOf(conversation) {
  const kind = conversationKindOf(conversation);

  switch (kind) {
    case CONVERSATION_KIND.DIRECT:
      return isInactiveCounterpart(conversation)
        ? "Colaborador inativado"
        : counterpartDetailOf(conversation.counterpart);
    case CONVERSATION_KIND.GENERAL_CHANNEL:
      return "Todos os colaboradores ativos da rede";
    case CONVERSATION_KIND.PROPERTY_CHANNEL:
      return conversation.readOnly ? "Canal somente leitura" : "Canal da sua propriedade";
    default:
      return participantsLabelOf(conversation);
  }
}

/**
 * Linha abaixo do nome no cabeçalho da conversa: "Grupo · 4 participantes",
 * "Canal · 1.248 participantes" (CHAT 22.10 e 22.18), "Canal · somente
 * leitura" (CHAT 22.19), "Colaborador inativado" (CHAT 22.20) ou o cargo e a
 * propriedade do colega.
 */
export function headerSubtitleOf(conversation) {
  const { kind, badge, detail } = describeConversation(conversation);

  if (kind === CONVERSATION_KIND.DIRECT) {
    return isInactiveCounterpart(conversation) ? "Colaborador inativado" : detail;
  }
  if (conversation?.readOnly) return [badge, "somente leitura"].join(DETAIL_SEPARATOR);

  return [badge, participantsLabelOf(conversation)].filter(Boolean).join(DETAIL_SEPARATOR);
}

/**
 * Aviso com o cadeado no lugar do campo de escrever (CHAT 22.18 a 22.20 e
 * 22.25): a conversa só leitura (`readOnly`), colega inativo (DEC-007 q2) ou
 * canal de propriedade inativada, ou a pessoa que não publica na conversa.
 * `null` quando ela escreve.
 */
export function lockNoticeOf(conversation) {
  const kind = conversationKindOf(conversation);

  if (conversation?.readOnly) {
    if (kind === CONVERSATION_KIND.DIRECT) {
      const name = conversation.counterpart?.name?.trim() || "Este colega";

      return `${name} foi inativado. Você vê o histórico, mas não pode enviar mensagens.`;
    }
    if (kind === CONVERSATION_KIND.PROPERTY_CHANNEL) {
      return "Canal só para leitura. Não há participantes nem mensagens novas.";
    }

    return "Conversa somente leitura. Você vê o histórico, mas não há mensagens novas.";
  }

  if (conversation?.viewer?.canPublish) return null;

  // "ler as mensagens" até a SPEC-030 trazer as reações (DEC-026 q7).
  if (kind === CONVERSATION_KIND.MANUAL_CHANNEL) {
    return "Quem gerencia o canal libera quem publica. Você pode ler as mensagens.";
  }

  return "Só quem tem permissão publica neste canal. Você pode ler as mensagens.";
}

/**
 * O que fica no rodapé da conversa: o campo de escrever, só com
 * `viewer.canPublish` e sem `readOnly` (DEC-003 q2, cenários 2.6 a 2.8), ou o
 * aviso com o cadeado. A leitura continua nos dois casos.
 */
export function composerStateOf(conversation) {
  const lockNotice = lockNoticeOf(conversation);

  return { canWrite: !lockNotice, lockNotice };
}

/** Situação de uma falha de carregamento. */
export const LOAD_FAILURE = Object.freeze({
  OFFLINE: "offline",
  NOT_FOUND: "not-found",
  ERROR: "error",
});

const NETWORK_FAILURE_CODES = new Set(["NETWORK_ERROR", "REQUEST_TIMEOUT"]);

/**
 * Sem conexão quando o pedido não chegou ao servidor (`status` 0, como o
 * cliente HTTP marca `NETWORK_ERROR` e `REQUEST_TIMEOUT`); conversa não
 * encontrada pelo `CONVERSATION_NOT_FOUND`, que também cobre quem não
 * participa mais; os demais, erro com "Tentar novamente".
 */
export function loadFailureOf(error) {
  if (!error) return null;
  if (NETWORK_FAILURE_CODES.has(error.code) || error.status === 0) return LOAD_FAILURE.OFFLINE;
  if (error.code === "CONVERSATION_NOT_FOUND") return LOAD_FAILURE.NOT_FOUND;

  return LOAD_FAILURE.ERROR;
}

/**
 * Junta as páginas da lista na ordem em que a API as devolve, sem repetir uma
 * conversa que já veio numa página anterior.
 */
export function mergeConversationPages(current, next) {
  const seen = new Set(current.map((item) => item.id));

  return [...current, ...next.filter((item) => !seen.has(item.id))];
}

/** "14:32" no dia, "Ontem" no dia anterior e "08/11" antes disso. */
export function formatLastActivity(isoDate, now = new Date()) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  const startOfDay = (value) =>
    new Date(value.getFullYear(), value.getMonth(), value.getDate()).getTime();
  const days = Math.round((startOfDay(now) - startOfDay(date)) / 86400000);

  if (days <= 0) {
    return new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", minute: "2-digit" }).format(date);
  }
  if (days === 1) return "Ontem";

  return new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit" }).format(date);
}

/** Divisão de data da conversa: "Hoje", "Ontem" e "20/11/2026" (CHAT 22.10 e 22.20). */
export function dayLabelOf(isoDate, now = new Date()) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  const startOfDay = (value) =>
    new Date(value.getFullYear(), value.getMonth(), value.getDate()).getTime();
  const days = Math.round((startOfDay(now) - startOfDay(date)) / 86400000);

  if (days <= 0) return "Hoje";
  if (days === 1) return "Ontem";

  return new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric" }).format(date);
}

// --- Mensagens (SPEC-024) -------------------------------------------------------

/** Hora da mensagem no balão: "14:32" (CHAT 24.01). */
export function formatMessageTime(isoDate) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  return new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", minute: "2-digit" }).format(date);
}

/** Primeiro nome, para o convite da conversa vazia (CHAT 24.03). */
export function firstNameOf(name) {
  return String(name ?? "").trim().split(/\s+/)[0] ?? "";
}

/**
 * Texto da última mensagem de anexo na lista (SPEC-029, plano, pendência 5;
 * decisão de quem executa a SPEC-029 em 2026-12-20). A imagem com legenda
 * mostra a legenda; o álbum (`attachmentCount` acima de 1), "Fotos".
 */
export const ATTACHMENT_PREVIEW_TEXT = Object.freeze({
  [MESSAGE_KIND.IMAGE]: "Foto",
  [MESSAGE_KIND.DOCUMENT]: "Documento",
  [MESSAGE_KIND.AUDIO]: "Áudio",
});
export const ALBUM_PREVIEW_TEXT = "Fotos";

function attachmentPreviewOf(lastMessage) {
  const body = lastMessage.body ?? "";
  if (lastMessage.deletion || body.trim()) return body;
  if (lastMessage.kind === MESSAGE_KIND.IMAGE && (lastMessage.attachmentCount ?? 1) > 1) {
    return ALBUM_PREVIEW_TEXT;
  }
  return ATTACHMENT_PREVIEW_TEXT[lastMessage.kind] ?? body;
}

/**
 * Prévia da última mensagem na lista (CHAT 24.11): "Você: …" na própria,
 * "<autor>: …" em grupo e canal e só o texto na conversa 1 pra 1. `null` sem
 * mensagem: a linha mostra o que a conversa é (`listSubtitleOf`).
 */
export function previewOf(conversation, viewerId) {
  const lastMessage = conversation?.lastMessage;
  if (!lastMessage) return null;

  // SPEC-030: a figurinha não tem texto (plano, pendência 6 da PO).
  const isSticker = lastMessage.kind === MESSAGE_KIND.STICKER && !lastMessage.deletion;
  const body = isSticker ? STICKER_PREVIEW_TEXT : attachmentPreviewOf(lastMessage);
  if (viewerId && lastMessage.authorId === viewerId) return `Você: ${body}`;
  if (conversation.type === CONVERSATION_TYPE.DIRECT) return body;

  // `authorName` é obrigatório no `MessagePreview` do contrato.
  return `${lastMessage.authorName}: ${body}`;
}

/** Aviso no lugar do campo de escrever depois da recusa 404 (caso de borda). */
export function removedNoticeOf(conversation) {
  switch (conversationKindOf(conversation)) {
    case CONVERSATION_KIND.GROUP:
      return "Você não participa mais deste grupo.";
    case CONVERSATION_KIND.DIRECT:
      return "Você não participa mais desta conversa.";
    default:
      return "Você não participa mais deste canal.";
  }
}

/** Aviso da recusa 403 ou 409 quando a conversa não explica o motivo (T055). */
export const CANNOT_WRITE_NOTICE = "Você não pode escrever nesta conversa.";
