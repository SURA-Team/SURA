import { DELETION_ERROR, DELETION_KIND, DELETION_STATUS } from "./useMessageDeletion";
import { EDIT_ERROR, EDIT_STATUS } from "./useMessageEditDraft";

// Textos das recusas e falhas da edição e da exclusão (SPEC-031; respostas da
// UX/UI na tarefa do Suricato 65f14020, de 2026-12-15). As camadas de estado
// (`useMessageEditDraft.js` e `useMessageDeletion.js`) não escrevem texto de
// tela: os textos são os dos frames, e ficam aqui, fora do `MessageBubble` e
// do `Composer`, que a SPEC-032 e a SPEC-034 também mudam.

// Abaixo do balão (CHAT 31.07, 31.12 e 31.13), com o "x" que dispensa.
export const EDIT_EXPIRED_TEXT = "Não foi editada: o prazo de 15 minutos acabou";
export const DELETE_EXPIRED_TEXT = "Não foi excluída: o prazo de 15 minutos acabou";
export const REMOVE_NOT_ALLOWED_TEXT = "Não foi removida: você não pode mais remover mensagens aqui";

// Na confirmação, acima dos botões (CHAT 31.14).
export const DELETION_CONNECTION_TEXTS = Object.freeze({
  [DELETION_KIND.DELETE]: "Não deu para excluir. Confira a internet e tente de novo.",
  [DELETION_KIND.REMOVE]: "Não deu para remover. Confira a internet e tente de novo.",
});

// No campo de escrever, acima da linha do campo (CHAT 31.17).
export const EDIT_SAVE_ERROR_TEXTS = Object.freeze({
  [EDIT_ERROR.CONNECTION]: "Não foi salva. Confira a internet e tente de novo.",
  [EDIT_ERROR.INVALID]: "Não foi salva. Revise o texto e tente de novo.",
});

/**
 * A recusa da exclusão que fica abaixo do balão, ou `null`: o 409 do prazo na
 * própria mensagem (CHAT 31.12) e o 403 ou 409 da moderação na de outra
 * pessoa (CHAT 31.13). Os outros casos não têm frame e ficam sem texto.
 *
 * @returns {{ messageId: string, text: string } | null}
 */
export function deletionRefusalOf(deletion) {
  if (!deletion || deletion.status !== DELETION_STATUS.IDLE || !deletion.messageId) return null;

  let text = null;
  if (deletion.kind === DELETION_KIND.DELETE && deletion.error === DELETION_ERROR.WINDOW_EXPIRED) {
    text = DELETE_EXPIRED_TEXT;
  } else if (deletion.kind === DELETION_KIND.REMOVE && deletion.error === DELETION_ERROR.NOT_ALLOWED) {
    text = REMOVE_NOT_ALLOWED_TEXT;
  }

  return text ? { messageId: deletion.messageId, text } : null;
}

/** A falha de rede na confirmação aberta (CHAT 31.14), ou `null`. */
export function deletionConnectionErrorOf(deletion) {
  if (deletion?.status !== DELETION_STATUS.CONFIRMING) return null;
  if (deletion.error !== DELETION_ERROR.CONNECTION) return null;

  return DELETION_CONNECTION_TEXTS[deletion.kind] ?? null;
}

/** A falha ao salvar a edição (CHAT 31.17), ou `null`. */
export function editSaveErrorOf(edit) {
  if (!edit || edit.status !== EDIT_STATUS.EDITING) return null;

  return EDIT_SAVE_ERROR_TEXTS[edit.error] ?? null;
}
