import { copyTextOf } from "@/features/chat/components/MessageActions/copy-text";
import { isKnownMessageKind } from "@/features/chat/message-change-model";
import { MESSAGE_KIND } from "@/services/chat/message-change-types";
import { isThreadReply } from "@/features/chat/reply-model";

// Textos do CHAT 30.01.
export const CREATE_TASK_ACTION = Object.freeze({
  label: "Criar tarefa",
  description: "Leva o texto e o link desta mensagem",
});

export const COPY_TEXT_ACTION = Object.freeze({ label: "Copiar texto" });

/** Id da seção da SPEC-030 (história 3) no menu de ações. */
export const REPLY_SECTION_ID = "reply";

/**
 * Seção "Responder citando" e "Responder em tópico" (SPEC-030, T054; CHAT
 * 30.01), no formato de seções do menu de ações. Aparece só para quem escreve
 * na conversa (`canWrite`, o mesmo do campo de escrever), o que deixa de fora
 * quem só lê o canal geral (cenário 3.6). A mensagem excluída, a de `kind`
 * desconhecido e a resposta em thread não têm a seção. O servidor recusa de
 * novo o que não vale (princípio VIII).
 *
 * SPEC-030 (T079; CHAT 30.01): com `onCreateTask`, "Criar tarefa" vem depois das
 * respostas, só na mensagem de texto: leva o texto e a origem para a criação de
 * tarefa. Sem `tasks.tasks.create`, a tela não passa `onCreateTask`, e a ação não
 * aparece (cenário 5.4).
 *
 * "Copiar texto" (DEC-089; AJUSTE-007; CHAT 30.01) vem por último e não depende de
 * escrever nem de conexão: aparece em toda mensagem com texto, também na legenda do
 * anexo e para quem só lê.
 *
 * @param {object | null} message
 * @param {{ canWrite?: boolean, onQuote?: (message: object) => void,
 *   onOpenThread?: (message: object) => void,
 *   onCreateTask?: (message: object) => void, onCopy?: (message: object) => void,
 *   isOffline?: boolean }} options
 */
export function replySectionOf(
  message,
  { canWrite = false, onQuote, onOpenThread, onCreateTask, onCopy, isOffline = false } = {},
) {
  const section = { id: REPLY_SECTION_ID, items: [] };
  if (!message || message.deletion || !isKnownMessageKind(message)) return section;

  if (canWrite && !isThreadReply(message)) {
    if (onQuote) section.items.push({ id: "quote", icon: "reply", label: "Responder citando", onPress: onQuote });
    if (onOpenThread) {
      section.items.push({ id: "thread", icon: "thread", label: "Responder em tópico", onPress: onOpenThread });
    }
    const isText = (message.kind ?? MESSAGE_KIND.TEXT) === MESSAGE_KIND.TEXT && Boolean(message.body);
    if (onCreateTask && isText) {
      section.items.push({
        id: "create-task",
        icon: "task",
        label: CREATE_TASK_ACTION.label,
        description: CREATE_TASK_ACTION.description,
        disabled: isOffline,
        onPress: onCreateTask,
      });
    }
  }
  if (onCopy && copyTextOf(message)) {
    section.items.push({ id: "copy", icon: "copy", label: COPY_TEXT_ACTION.label, onPress: onCopy });
  }

  return section;
}
