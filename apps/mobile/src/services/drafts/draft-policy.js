import { DRAFT_CONFIG } from "./draft-config";

// Regras puras do rascunho dos formulários (SPEC-014): valor vazio, chaves,
// divisão em partes e validade (D1 e D10).

export const DRAFT_FORMAT_VERSION = 1;
export const DRAFT_INDEX_KEY = "sura.drafts.index";
// O SecureStore pode recusar valores grandes; algumas versões do iOS recusaram
// valores acima de cerca de 2.048 bytes (D1).
export const MAX_PART_BYTES = 2000;

const HOUR_MS = 60 * 60 * 1000;
const DAY_MS = 24 * HOUR_MS;

/**
 * Valor vazio não entra no rascunho: `null`, `undefined`, texto só com
 * espaços, lista vazia e objeto sem nenhum valor preenchido (data-model.md).
 */
export function isEmptyValue(value) {
  if (value === null || value === undefined) return true;
  if (typeof value === "string") return value.trim() === "";
  if (Array.isArray(value)) return value.every(isEmptyValue);
  if (typeof value === "object") {
    return Object.values(value).every(isEmptyValue);
  }
  return false;
}

/** Chave da parte `part` do rascunho: `sura.draft.<userId>.<formType>.<n>`. */
export function draftKey(userId, formType, part) {
  return `sura.draft.${userId}.${formType}.${part}`;
}

/**
 * Divide o texto em partes de até `maxBytes` bytes em UTF-8, sem cortar um
 * caractere ao meio.
 */
export function splitIntoParts(text, maxBytes = MAX_PART_BYTES) {
  const parts = [];
  let current = "";
  let currentBytes = 0;

  for (const char of text) {
    const charBytes = utf8Length(char);
    if (currentBytes + charBytes > maxBytes && current !== "") {
      parts.push(current);
      current = "";
      currentBytes = 0;
    }
    current += char;
    currentBytes += charBytes;
  }

  if (current !== "" || parts.length === 0) parts.push(current);
  return parts;
}

export function joinParts(parts) {
  return parts.join("");
}

export function utf8Length(text) {
  return new TextEncoder().encode(text).byteLength;
}

/**
 * Confere o formato lido: versão conhecida e usuário e tipo iguais aos da chave
 * (data-model.md, validação na leitura).
 */
export function isValidDraft(draft, userId, formType) {
  return (
    draft !== null &&
    typeof draft === "object" &&
    draft.version === DRAFT_FORMAT_VERSION &&
    draft.userId === userId &&
    draft.formType === formType &&
    Number.isFinite(draft.updatedAt) &&
    draft.values !== null &&
    typeof draft.values === "object" &&
    Array.isArray(draft.attachments)
  );
}

/**
 * O rascunho vence quando `agora - updatedAt` passa de `validityDays` × 24
 * horas, ou quando `updatedAt` está mais de 24 horas no futuro (relógio
 * adiantado e depois corrigido) (D10, D12).
 */
export function isExpired(
  updatedAt,
  now = Date.now(),
  validityDays = DRAFT_CONFIG.validityDays,
) {
  if (!Number.isFinite(updatedAt)) return true;
  if (updatedAt - now > DAY_MS) return true;
  return now - updatedAt > validityDays * DAY_MS;
}
