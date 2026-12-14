import { isKnownMessageKind, messageChangeActionsOf, remainingEditMsOf } from "@/features/chat/message-change-model";
import useEditWindowRemaining from "@/features/chat/useEditWindowRemaining";
import useRealtimeStatus from "@/features/chat/useRealtimeStatus";
import { colors } from "@/theme";

/** Id da seção desta spec no menu de ações (plano, N15). */
export const CHANGE_SECTION_ID = "change";

// Textos dos frames CHAT 31.02, 31.04 e 31.11.
export const OFFLINE_ITEM_DESCRIPTION = "Indisponível sem internet";
export const WINDOW_CLOSED_NOTE = "Editar e excluir ficam disponíveis por 15 minutos após o envio.";
export const NOT_AUTHOR_NOTE = "Só o autor edita e exclui a própria mensagem.";
// Descrição de "Remover mensagem" para o dono do grupo (CHAT 31.03). O frame
// não desenha a do dono do canal manual nem a de quem tem a permissão de
// moderação: nesses casos, o item fica sem descrição (pedido à UX/UI).
export const GROUP_OWNER_REMOVE_DESCRIPTION = "Como dono do grupo, você remove mensagens a qualquer momento";

const MINUTE_MS = 60 * 1000;

/**
 * Selo do tempo restante para editar e excluir (CHAT 31.01, FR-008). O frame
 * mostra minutos inteiros; a contagem arredonda para cima, e o último minuto
 * aparece como "1 min" até o prazo acabar.
 */
export function remainingNoticeOf(remainingMs) {
  const minutes = Math.ceil(remainingMs / MINUTE_MS);

  return `Editar e excluir disponíveis por mais ${minutes} min`;
}

/**
 * A seção desta spec para a mensagem, sem React (para os testes).
 *
 * - A própria mensagem, antes de `editableUntil`: o selo com o tempo restante
 *   (CHAT 31.01), "Editar", com `viewer.canPublish` (T041), e "Excluir" (T060).
 * - Sem conexão: "Editar" e "Excluir" aparecem indisponíveis, com
 *   "Indisponível sem internet", e sem o selo (CHAT 31.11).
 * - A própria mensagem depois do prazo: só a nota do CHAT 31.02.
 * - A mensagem de outra pessoa, sem a moderação: só a nota do CHAT 31.04.
 * - A mensagem de outra pessoa, com `viewer.canModerateMessages`: "Remover
 *   mensagem" (T071; CHAT 31.03).
 * - A mensagem excluída ou de `kind` desconhecido: nada (DEC-100 q2).
 *
 * O prazo e quem pode vêm do servidor (`editableUntil`, `viewer`; princípio
 * VIII): a seção só os mostra, e o servidor confere de novo.
 *
 * @param {object | null} message
 * @param {{ viewerId?: string, viewer?: object, isOffline?: boolean, now?: number,
 *   onEdit?: (message: object) => void, onDelete?: (message: object) => void,
 *   onRemove?: (message: object) => void, isGroupOwner?: boolean }} options
 *   `isGroupOwner`: a pessoa é a dona do grupo aberto (descrição do CHAT 31.03).
 */
export function changeSectionOf(
  message,
  { viewerId, viewer, isOffline = false, now = Date.now(), onEdit, onDelete, onRemove, isGroupOwner = false } = {},
) {
  const section = { id: CHANGE_SECTION_ID, items: [] };
  if (!message || message.deletion || !isKnownMessageKind(message)) return section;

  // O que a pessoa poderia fazer com conexão: sem ela, aparece indisponível.
  const actions = messageChangeActionsOf(message, { viewerId, viewer, isOffline: false, now });
  const isOwn = Boolean(viewerId) && message.author?.id === viewerId;

  if (actions.edit && onEdit) {
    section.items.push({
      id: "edit",
      icon: "pencil",
      iconColor: isOffline ? colors.palette.grey[500] : colors.palette.grey[900],
      label: "Editar",
      labelColor: colors.palette.primary[600],
      description: isOffline ? OFFLINE_ITEM_DESCRIPTION : undefined,
      disabled: isOffline,
      onPress: onEdit,
    });
  }

  // "Excluir" (T060; CHAT 31.01 e, sem conexão, 31.11): rótulo e ícone em
  // vermelho; indisponível, em cinza, com a mesma descrição de "Editar".
  if (actions.delete && onDelete) {
    section.items.push({
      id: "delete",
      icon: "trash",
      iconColor: isOffline ? colors.palette.grey[500] : colors.palette.red[700],
      label: "Excluir",
      labelColor: isOffline ? colors.palette.grey[500] : colors.palette.red[700],
      description: isOffline ? OFFLINE_ITEM_DESCRIPTION : undefined,
      disabled: isOffline,
      onPress: onDelete,
    });
  }

  // "Remover mensagem" (T071; CHAT 31.03): só na mensagem de outra pessoa, com
  // `viewer.canModerateMessages`, a qualquer tempo. Sem conexão, como "Excluir"
  // no CHAT 31.11 (o frame da moderação sem conexão não existe).
  if (actions.remove && onRemove) {
    let description = isGroupOwner ? GROUP_OWNER_REMOVE_DESCRIPTION : undefined;
    if (isOffline) description = OFFLINE_ITEM_DESCRIPTION;

    section.items.push({
      id: "remove",
      icon: "shield-check",
      iconColor: isOffline ? colors.palette.grey[500] : colors.palette.red[700],
      label: "Remover mensagem",
      labelColor: isOffline ? colors.palette.grey[500] : colors.palette.red[700],
      description,
      disabled: isOffline,
      onPress: onRemove,
    });
  }

  if (isOwn && (actions.edit || actions.delete)) {
    if (!isOffline) section.badge = { icon: "clock-outline", text: remainingNoticeOf(remainingEditMsOf(message, now)) };
  } else if (isOwn) {
    section.note = WINDOW_CLOSED_NOTE;
  } else if (!actions.remove) {
    section.note = NOT_AUTHOR_NOTE;
  }

  return section;
}

/**
 * As entradas desta spec no menu de ações da mensagem (SPEC-031, T022, T041 e
 * T045; CHAT 31.01, 31.02, 31.04 e 31.11), no formato de seções da SPEC-034
 * (plano, N15).
 *
 * @param {object} params
 * @param {object | null} params.message a mensagem com o menu aberto: a
 *   contagem do tempo restante só anda enquanto ele está aberto.
 * @param {object} [params.viewer] `viewer` da conversa aberta.
 * @param {string} [params.viewerId]
 * @param {(message: object) => void} [params.onEdit] abre o modo de edição.
 * @param {(message: object) => void} [params.onDelete] pede a confirmação da
 *   exclusão (CHAT 31.08).
 * @param {(message: object) => void} [params.onRemove] pede a confirmação da
 *   remoção pela moderação (CHAT 31.09).
 * @param {boolean} [params.isGroupOwner]
 * @returns {{ sectionsFor: (message: object) => object[] }}
 */
export default function useMessageChangeActions({
  message,
  viewer,
  viewerId,
  onEdit,
  onDelete,
  onRemove,
  isGroupOwner,
}) {
  const { isOffline } = useRealtimeStatus();
  // Renderiza de novo a cada segundo com o menu aberto, para o selo contar e
  // as ações sumirem quando o prazo acaba (CHAT 31.02).
  useEditWindowRemaining(message);

  function sectionsFor(target) {
    if (!target) return [];

    return [changeSectionOf(target, { viewerId, viewer, isOffline, onEdit, onDelete, onRemove, isGroupOwner })];
  }

  return { sectionsFor };
}
