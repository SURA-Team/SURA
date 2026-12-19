import * as SecureStore from "expo-secure-store";
import {
  DRAFT_FORMAT_VERSION,
  DRAFT_INDEX_KEY,
  draftKey,
  isValidDraft,
  joinParts,
  splitIntoParts,
} from "./draft-policy";

// Armazenamento dos valores do rascunho no Android e no iOS (SPEC-014, D1): o
// JSON vai para o SecureStore em partes de até 2.000 bytes, e um índice lista
// os rascunhos, porque o SecureStore não enumera chaves. Na web,
// `draft-store.web.js`. Nenhum valor do rascunho vai para log.

const secureStoreOptions = {
  keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
};

// As operações rodam uma de cada vez, para o índice não ser gravado por duas
// operações ao mesmo tempo.
let queue = Promise.resolve();

function serialize(operation) {
  const result = queue.then(operation, operation);
  queue = result.catch(() => {});
  return result;
}

async function readIndex() {
  const value = await SecureStore.getItemAsync(DRAFT_INDEX_KEY, secureStoreOptions);
  if (!value) return [];

  try {
    const index = JSON.parse(value);
    return Array.isArray(index) ? index.filter(isIndexEntry) : [];
  } catch {
    return [];
  }
}

function isIndexEntry(entry) {
  return (
    entry !== null &&
    typeof entry === "object" &&
    typeof entry.userId === "string" &&
    typeof entry.formType === "string" &&
    Number.isInteger(entry.parts) &&
    entry.parts > 0
  );
}

async function writeIndex(index) {
  await SecureStore.setItemAsync(
    DRAFT_INDEX_KEY,
    JSON.stringify(index),
    secureStoreOptions,
  );
}

function sameDraft(entry, userId, formType) {
  return entry.userId === userId && entry.formType === formType;
}

async function deleteParts(userId, formType, from, to) {
  for (let part = from; part < to; part += 1) {
    await SecureStore.deleteItemAsync(
      draftKey(userId, formType, part),
      secureStoreOptions,
    );
  }
}

async function removeFromStore(index, userId, formType) {
  const entry = index.find((item) => sameDraft(item, userId, formType));
  if (!entry) return;

  // O índice é atualizado antes de as partes serem apagadas (data-model.md).
  await writeIndex(index.filter((item) => item !== entry));
  await deleteParts(userId, formType, 0, entry.parts);
}

/**
 * Lê o rascunho do usuário e do tipo. Parte faltando, JSON inválido, versão
 * desconhecida ou usuário e tipo diferentes da chave: o rascunho é tratado como
 * inexistente e apagado (data-model.md). A validade é conferida por quem lê.
 *
 * @returns {Promise<object | null>}
 */
export function readDraft(userId, formType) {
  return serialize(async () => {
    const index = await readIndex();
    const entry = index.find((item) => sameDraft(item, userId, formType));
    if (!entry) return null;

    const parts = [];
    for (let part = 0; part < entry.parts; part += 1) {
      const value = await SecureStore.getItemAsync(
        draftKey(userId, formType, part),
        secureStoreOptions,
      );
      if (value === null || value === undefined) {
        await removeFromStore(index, userId, formType);
        return null;
      }
      parts.push(value);
    }

    let draft;
    try {
      draft = JSON.parse(joinParts(parts));
    } catch {
      draft = null;
    }

    if (!isValidDraft(draft, userId, formType)) {
      await removeFromStore(index, userId, formType);
      return null;
    }

    return draft;
  });
}

/** Grava o rascunho: as partes primeiro, depois o índice (D1). */
export function writeDraft(draft) {
  return serialize(async () => {
    const { userId, formType } = draft;
    const parts = splitIntoParts(
      JSON.stringify({ ...draft, version: DRAFT_FORMAT_VERSION }),
    );

    for (let part = 0; part < parts.length; part += 1) {
      await SecureStore.setItemAsync(
        draftKey(userId, formType, part),
        parts[part],
        secureStoreOptions,
      );
    }

    const index = await readIndex();
    const previous = index.find((item) => sameDraft(item, userId, formType));
    const entry = { userId, formType, parts: parts.length, updatedAt: draft.updatedAt };
    await writeIndex([
      ...index.filter((item) => item !== previous),
      entry,
    ]);

    // Partes que sobraram de uma gravação maior.
    if (previous && previous.parts > parts.length) {
      await deleteParts(userId, formType, parts.length, previous.parts);
    }
  });
}

/** Apaga o rascunho do usuário e do tipo, sem as cópias de arquivo. */
export function deleteDraft(userId, formType) {
  return serialize(async () => {
    await removeFromStore(await readIndex(), userId, formType);
  });
}

/** Rascunhos guardados no aparelho: `{ userId, formType, parts, updatedAt }`. */
export function listDrafts() {
  return serialize(readIndex);
}
