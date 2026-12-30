import { plainText } from "@/features/chat/markdown";
import { ApiRequestError } from "../http/errors";
import { mockLatency } from "../mocks/mock-latency";
import {
  CHAT_CURSOR_LIMIT,
  CHAT_MAX_PAGE_SIZE,
  REQUEST_FOLDER,
  SAVED_MESSAGES_ERROR_CODES,
  SEARCH_EXCERPT_MAX_LENGTH,
  SEARCH_QUERY_MAX_LENGTH,
  SEARCH_QUERY_MIN_LENGTH,
  SEARCH_REQUEST_STATUS,
} from "./chat-types";
import * as chatMock from "./chat-service.mock";
import { listMessageCategories } from "./saved-messages-service.mock";

// Mock de cliente da busca no histórico (SPEC-033, ADR-021), com o
// comportamento mínimo do contrato `chat.openapi.yaml` 0.6.0, tag "Busca".
//
// Não guarda estado próprio: lê só pelas operações públicas do mock do Chat e
// do mock das mensagens salvas, como o mock das salvas faz. Assim, o alcance é
// o mesmo da leitura (DEC-017 q2): as conversas de `listConversations`
// (inclusive as de que a pessoa saiu, SPEC-026), as solicitações pendentes e
// arquivadas de `listConversationRequests` (com `requestStatus`; a excluída
// some, DEC-015 q3) e, em cada uma, as mensagens que `listConversationMessages`
// devolve à pessoa, que já respeitam os períodos. A mensagem excluída (SPEC-031)
// e a sem texto ficam de fora; a editada vale pelo texto atual.
//
// Regras do servidor repetidas só aqui (plano, N8; pesquisa, R6): `q` de 2 a
// 100 caracteres, sem caixa e sem acento, sobre o texto sem os símbolos de
// formatação (SPEC-032); sem `q`, ao menos um filtro; `createdTo` exclusivo; a
// categoria de outra pessoa responde 404; o trecho de até 160 caracteres em
// volta da primeira ocorrência; a ordem da mais recente para a mais antiga,
// com o cursor `(createdAt, id)`. O mock não reproduz a busca por começo de
// palavra do índice do PostgreSQL: procura o trecho em qualquer posição.
//
// Como no mock das salvas, ler as mensagens pelo mock do Chat conta como
// entrega para os recibos da SPEC-025.

const ID_MAX_LENGTH = 64;

// --- Erros -------------------------------------------------------------------

function validationError(field) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
}

function categoryNotFound() {
  return new ApiRequestError("Categoria não encontrada.", {
    status: 404,
    code: SAVED_MESSAGES_ERROR_CODES.MESSAGE_CATEGORY_NOT_FOUND,
  });
}

// --- Texto -------------------------------------------------------------------

/** Um caractere sem acento e sem caixa; pode virar vazio (marca combinante). */
function foldChar(char) {
  return char.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}

/** Espaços em sequência, inclusive a quebra de linha, valem como um espaço. */
function collapseSpaces(text) {
  return text.replace(/\s+/g, " ");
}

/**
 * O texto sem acento e sem caixa, com a posição de cada caractere dele no
 * texto original, para o trecho voltar ao texto como foi escrito.
 */
function foldWithPositions(text) {
  let folded = "";
  const positions = [];
  const chars = Array.from(text);

  chars.forEach((char, index) => {
    for (const part of Array.from(foldChar(char))) {
      folded += part;
      positions.push(index);
    }
  });

  return { folded, positions, chars };
}

function foldText(text) {
  return collapseSpaces(foldWithPositions(text).folded);
}

/**
 * Trecho de até 160 caracteres em volta da primeira ocorrência de `query`, com
 * reticências nas pontas cortadas; sem `query`, o começo do texto.
 */
export function buildMockExcerpt(text, query) {
  const { folded, positions, chars } = foldWithPositions(text);
  const max = SEARCH_EXCERPT_MAX_LENGTH;
  if (chars.length <= max) return text;

  const found = query ? folded.indexOf(foldText(query)) : -1;
  const center = found >= 0 ? positions[found] : 0;
  const room = max - 2;
  let start = found >= 0 ? Math.max(0, center - Math.floor(room / 3)) : 0;
  start = Math.min(start, chars.length - room);
  const end = Math.min(chars.length, start + room);
  const head = start > 0 ? "…" : "";
  const tail = end < chars.length ? "…" : "";
  const body = chars.slice(start, end).join("");

  return Array.from(`${head}${body}${tail}`).slice(0, max).join("");
}

// --- Parâmetros ----------------------------------------------------------------

function readQuery(q) {
  if (q === undefined || q === null) return "";

  const value = collapseSpaces(String(q)).trim();
  const length = Array.from(value).length;
  // Como no servidor, os símbolos não contam para o mínimo: "J." e "!!" são recusados.
  const letters = value.match(/[\p{L}\p{N}]/gu)?.length ?? 0;
  if (length > 0 && (letters < SEARCH_QUERY_MIN_LENGTH || length > SEARCH_QUERY_MAX_LENGTH)) {
    throw validationError("q");
  }

  return value;
}

function readOptionalId(value, field) {
  if (value === undefined || value === null || value === "") return null;

  const id = String(value).trim();
  if (!id || id.length > ID_MAX_LENGTH) throw validationError(field);

  return id;
}

function readInstant(value, field) {
  if (value === undefined || value === null || value === "") return null;

  const time = new Date(value).getTime();
  if (Number.isNaN(time)) throw validationError(field);

  return time;
}

function readLimit(limit) {
  if (limit === undefined || limit === null) return CHAT_CURSOR_LIMIT;

  const value = Number(limit);
  if (!Number.isInteger(value) || value < 1 || value > CHAT_MAX_PAGE_SIZE) {
    throw validationError("limit");
  }

  return value;
}

// Cursor opaco como o das salvas: o prefixo, o limite e a posição do último
// item. Com outro `limit`, é recusado.
function decodeCursor(cursor, limit, prefix) {
  if (cursor === undefined || cursor === null) return null;

  const parts = String(cursor).split("~");
  if (parts.length !== 4 || parts[0] !== prefix || Number(parts[1]) !== limit) {
    throw validationError("cursor");
  }

  return { first: parts[2], second: parts[3] };
}

// --- Conversas que a pessoa lê ---------------------------------------------------

async function allPages(fetchPage) {
  const items = [];
  let cursor;

  do {
    const page = await fetchPage(cursor);
    items.push(...(page.items ?? []));
    cursor = page.nextCursor ?? undefined;
  } while (cursor);

  return items;
}

/** `SavedMessageConversation`: os campos de `ConversationSummary` que dizem de onde veio. */
function searchConversationOf(conversation) {
  const result = { id: conversation.id, type: conversation.type };

  for (const field of ["channelKind", "name", "counterpart", "property"]) {
    if (conversation[field] !== undefined) result[field] = conversation[field];
  }

  return result;
}

/**
 * As conversas que a pessoa lê, com `requestStatus` nas solicitações ainda não
 * aceitas: `[{ conversation, requestStatus }]`.
 */
async function readableConversations(context) {
  const listed = await allPages((cursor) =>
    chatMock.listConversations({ cursor, limit: CHAT_MAX_PAGE_SIZE }, context),
  );
  const result = listed.map((conversation) => ({ conversation, requestStatus: null }));

  for (const [folder, requestStatus] of [
    [REQUEST_FOLDER.INBOX, SEARCH_REQUEST_STATUS.PENDING],
    [REQUEST_FOLDER.ARCHIVED, SEARCH_REQUEST_STATUS.ARCHIVED],
  ]) {
    const requests = await allPages((cursor) =>
      chatMock.listConversationRequests({ folder, cursor, limit: CHAT_MAX_PAGE_SIZE }, context),
    );
    for (const request of requests) {
      const conversation = await chatMock.getConversation(request.conversationId, context);
      result.push({ conversation, requestStatus });
    }
  }

  return result;
}

/** Todas as mensagens que a pessoa lê na conversa, como `listConversationMessages` as devolve. */
async function readableMessages(conversationId, context) {
  const items = [];
  let afterSeq = 0;

  for (;;) {
    const page = await chatMock.listConversationMessages(
      conversationId,
      { afterSeq, limit: CHAT_MAX_PAGE_SIZE },
      context,
    );
    items.push(...page.items);
    if (!page.hasMore || page.items.length === 0) return items;

    afterSeq = page.items[page.items.length - 1].seq;
  }
}

function compareDesc(a, b) {
  if (a.createdAt !== b.createdAt) return a.createdAt < b.createdAt ? 1 : -1;
  if (a.id === b.id) return 0;

  return a.id < b.id ? 1 : -1;
}

// --- Operações -------------------------------------------------------------------

/** `searchMessages`. */
export async function searchMessages(
  { q, senderId, createdFrom, createdTo, conversationId, categoryId, cursor, limit } = {},
  context = {},
) {
  await mockLatency();
  const query = readQuery(q);
  const sender = readOptionalId(senderId, "senderId");
  const conversationFilter = readOptionalId(conversationId, "conversationId");
  const categoryFilter = readOptionalId(categoryId, "categoryId");
  const from = readInstant(createdFrom, "createdFrom");
  const to = readInstant(createdTo, "createdTo");
  if (from !== null && to !== null && to <= from) throw validationError("createdTo");

  const hasFilter = Boolean(sender || conversationFilter || categoryFilter || from !== null || to !== null);
  if (!query && !hasFilter) throw validationError("q");

  const pageLimit = readLimit(limit);
  const after = decodeCursor(cursor, pageLimit, "q1");

  if (categoryFilter) {
    const { items: categories } = await listMessageCategories(context);
    if (!categories.some((category) => category.id === categoryFilter)) throw categoryNotFound();
  }

  const foldedQuery = query ? foldText(query) : "";
  const found = [];

  // A conversa que a pessoa não lê dá página vazia, sem revelar que existe (N3).
  const conversations = (await readableConversations(context)).filter(
    ({ conversation }) => !conversationFilter || conversation.id === conversationFilter,
  );

  for (const { conversation, requestStatus } of conversations) {
    for (const message of await readableMessages(conversation.id, context)) {
      if (message.deletion) continue;

      const text = plainText(message.body ?? "");
      if (!text.trim()) continue;
      if (sender && message.author?.id !== sender) continue;

      const time = new Date(message.createdAt).getTime();
      if (from !== null && time < from) continue;
      if (to !== null && time >= to) continue;
      if (
        categoryFilter &&
        !(message.viewerMarks?.categories ?? []).some((category) => category.id === categoryFilter)
      ) {
        continue;
      }
      if (foldedQuery && !foldText(text).includes(foldedQuery)) continue;

      const { clientMessageId: _authorOnly, ...visible } = message;
      found.push({
        message: visible,
        conversation: searchConversationOf(conversation),
        excerpt: buildMockExcerpt(text, query),
        ...(requestStatus ? { requestStatus } : {}),
      });
    }
  }

  found.sort((a, b) => compareDesc(a.message, b.message));
  const remaining = after
    ? found.filter(
        (item) => compareDesc({ createdAt: after.first, id: after.second }, item.message) < 0,
      )
    : found;
  const items = remaining.slice(0, pageLimit);
  const last = items[items.length - 1];

  return {
    items,
    nextCursor:
      remaining.length > pageLimit
        ? `q1~${pageLimit}~${last.message.createdAt}~${last.message.id}`
        : null,
  };
}

/**
 * `listSearchPeople`: quem escreveu nas conversas que a pessoa lê, dentro dos
 * períodos dela, mais os colegas das conversas 1 pra 1 e a própria pessoa,
 * pelo nome. É a aproximação do mock para "quem estava na conversa enquanto a
 * pessoa podia lê-la" (plano, N4).
 */
export async function listSearchPeople({ search, cursor, limit } = {}, context = {}) {
  await mockLatency();
  const term = search === undefined || search === null ? "" : String(search).trim();
  const termLength = Array.from(term).length;
  if (termLength > 0 && (termLength < SEARCH_QUERY_MIN_LENGTH || termLength > SEARCH_QUERY_MAX_LENGTH)) {
    throw validationError("search");
  }

  const pageLimit = readLimit(limit);
  const after = decodeCursor(cursor, pageLimit, "p1");
  const people = new Map();
  const remember = (profile) => {
    if (profile?.id && profile.name && !people.has(profile.id)) people.set(profile.id, profile);
  };

  for (const { conversation } of await readableConversations(context)) {
    remember(conversation.counterpart);
    for (const message of await readableMessages(conversation.id, context)) remember(message.author);
  }

  const foldedTerm = term ? foldText(term) : "";
  const sorted = [...people.values()]
    .filter((profile) => !foldedTerm || foldText(profile.name).includes(foldedTerm))
    .map(({ contactRestricted: _directoryOnly, ...profile }) => profile)
    .sort((a, b) => a.name.localeCompare(b.name, "pt-BR") || (a.id < b.id ? -1 : 1));
  const start = after ? sorted.findIndex((profile) => profile.id === after.second) + 1 : 0;
  const items = sorted.slice(start, start + pageLimit);
  const last = items[items.length - 1];

  return {
    items,
    nextCursor:
      sorted.length > start + pageLimit ? `p1~${pageLimit}~${encodeURIComponent(last.name)}~${last.id}` : null,
  };
}
