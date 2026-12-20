import {
  DRAFT_FORMAT_VERSION,
  DRAFT_INDEX_KEY,
  draftKey,
  isValidDraft,
} from "./draft-policy";

// Armazenamento dos valores do rascunho na web (SPEC-014, D3): `sessionStorage`,
// como a sessão em `token-storage.js`, que some ao fechar a aba. A interface é a
// mesma de `draft-store.js`. Sem cópia de arquivo: `attachments` guarda só os
// metadados, com `localUri` nulo. Nenhum valor do rascunho vai para log.

function getStorage() {
  try {
    return globalThis.sessionStorage ?? null;
  } catch {
    return null;
  }
}

function readIndex(storage) {
  try {
    const index = JSON.parse(storage.getItem(DRAFT_INDEX_KEY) ?? "[]");
    return Array.isArray(index) ? index : [];
  } catch {
    return [];
  }
}

function sameDraft(entry, userId, formType) {
  return entry?.userId === userId && entry?.formType === formType;
}

function removeFromStorage(storage, userId, formType) {
  const index = readIndex(storage);
  storage.setItem(
    DRAFT_INDEX_KEY,
    JSON.stringify(index.filter((entry) => !sameDraft(entry, userId, formType))),
  );
  storage.removeItem(draftKey(userId, formType, 0));
}

export async function readDraft(userId, formType) {
  const storage = getStorage();
  if (!storage) return null;

  const value = storage.getItem(draftKey(userId, formType, 0));
  if (value === null) {
    if (readIndex(storage).some((entry) => sameDraft(entry, userId, formType))) {
      removeFromStorage(storage, userId, formType);
    }
    return null;
  }

  let draft;
  try {
    draft = JSON.parse(value);
  } catch {
    draft = null;
  }

  if (!isValidDraft(draft, userId, formType)) {
    removeFromStorage(storage, userId, formType);
    return null;
  }

  return draft;
}

export async function writeDraft(draft) {
  const storage = getStorage();
  if (!storage) return;

  const { userId, formType } = draft;
  const attachments = (draft.attachments ?? []).map((attachment) => ({
    ...attachment,
    localUri: null,
  }));
  storage.setItem(
    draftKey(userId, formType, 0),
    JSON.stringify({ ...draft, attachments, version: DRAFT_FORMAT_VERSION }),
  );

  const index = readIndex(storage).filter(
    (entry) => !sameDraft(entry, userId, formType),
  );
  storage.setItem(
    DRAFT_INDEX_KEY,
    JSON.stringify([...index, { userId, formType, parts: 1, updatedAt: draft.updatedAt }]),
  );
}

export async function deleteDraft(userId, formType) {
  const storage = getStorage();
  if (!storage) return;

  removeFromStorage(storage, userId, formType);
}

export async function listDrafts() {
  const storage = getStorage();
  return storage ? readIndex(storage) : [];
}
