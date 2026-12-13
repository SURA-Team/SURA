import {
  deleteAllDraftFiles,
  deleteDraftFiles,
  deleteOtherUsersDraftFiles,
} from "./draft-files";
import { isExpired } from "./draft-policy";
import { deleteDraft, listDrafts } from "./draft-store";

// Limpeza dos rascunhos fora do formulário (SPEC-014, D5): fim da sessão,
// troca de usuário e reinstalação. Nenhuma função lança erro para quem chama: a
// limpeza que falhar não pode impedir o logout nem o login.

/** Apaga todos os rascunhos do aparelho e as cópias (logout, fim da sessão). */
export async function clearAllDrafts() {
  try {
    const drafts = await listDrafts();
    for (const draft of drafts) {
      await deleteDraft(draft.userId, draft.formType).catch(() => {});
    }
  } catch {
    // O índice ilegível não impede apagar as cópias.
  }

  await deleteAllDraftFiles().catch(() => {});
}

/** Apaga os rascunhos e as cópias que não são do usuário (troca de usuário). */
export async function clearDraftsExceptUser(userId) {
  try {
    const drafts = await listDrafts();
    for (const draft of drafts) {
      if (draft.userId !== userId) {
        await deleteDraft(draft.userId, draft.formType).catch(() => {});
      }
    }
  } catch {
    // O índice ilegível não impede apagar as cópias.
  }

  await deleteOtherUsersDraftFiles(userId).catch(() => {});
}

/**
 * Apaga os rascunhos vencidos de todos os tipos e usuários, com as cópias, e
 * mantém os válidos (D4, D10). Roda na abertura do app e quando ele volta ao
 * primeiro plano, com qualquer configuração (D12).
 */
export async function sweepExpiredDrafts(now = Date.now()) {
  try {
    const drafts = await listDrafts();
    for (const draft of drafts) {
      if (!isExpired(draft.updatedAt, now)) continue;
      await deleteDraft(draft.userId, draft.formType).catch(() => {});
      await deleteDraftFiles(draft.userId, draft.formType).catch(() => {});
    }
  } catch {
    // A varredura que falhar roda de novo na próxima abertura.
  }
}
