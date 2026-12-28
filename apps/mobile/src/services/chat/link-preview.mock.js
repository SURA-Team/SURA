import { ApiRequestError } from "../http/errors";
import { CHAT_ERROR_CODES, LINK_PREVIEW_STATUS } from "./chat-types";
import { LINK_PREVIEW_IMAGE_CACHE_POLICY } from "./link-preview-image-route";
import { firstLink } from "@/features/chat/markdown";

// Prévias de link do mock de cliente do Chat (SPEC-032, T063; ADR-021), usadas
// por `chat-service.mock.js`. Seguem o contrato de `createLinkPreview`, de
// `sendMessage` com `linkPreviewId` e de `getLinkPreviewImage`, sem buscar
// página nenhuma: `exemplo.com.br` (e `www.exemplo.com.br`) tem prévia pronta,
// com imagem de exemplo local; os demais endereços, `unavailable`. Guardadas
// em memória, como o resto do mock.

/** Validade da prévia pendente: 60 minutos (`CHAT_LINK_PREVIEW_TTL_SECONDS`). */
export const MOCK_LINK_PREVIEW_TTL_MS = 60 * 60 * 1000;
const URL_MAX_LENGTH = 2048;
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const READY_HOSTS = new Set(["exemplo.com.br", "www.exemplo.com.br"]);

const MOCK_IMAGE = require("../../../assets/images/properties/sede-1.png");

let previews = new Map();
let counter = 0;

/** Volta ao estado inicial, sem prévias. Chamado por `resetChatMock`. */
export function resetLinkPreviewMock() {
  previews = new Map();
  counter = 0;
}

function nextPreviewId() {
  counter += 1;

  return `00000000-0000-4000-8000-${String(counter).padStart(12, "0")}`;
}

function validationError(field) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
}

function notFound() {
  return new ApiRequestError("Imagem da prévia não encontrada.", {
    status: 404,
    code: CHAT_ERROR_CODES.LINK_PREVIEW_NOT_FOUND,
  });
}

/** `url` de `LinkPreviewInput`: `http` ou `https`, com servidor, até 2.048. */
function readUrl(url) {
  if (typeof url !== "string" || url.length < 1 || url.length > URL_MAX_LENGTH) {
    throw validationError("url");
  }

  const match = /^https?:\/\/([^/?#:@\s]+)/i.exec(url);
  if (!match) throw validationError("url");

  return { url, host: match[1].toLowerCase() };
}

/** `linkPreviewId` de `SendMessageInput`: ausente ou UUID; fora disso, HTTP 400. */
export function readLinkPreviewId(linkPreviewId) {
  if (linkPreviewId === undefined || linkPreviewId === null) return null;
  if (typeof linkPreviewId !== "string" || !UUID_PATTERN.test(linkPreviewId)) {
    throw validationError("linkPreviewId");
  }

  return linkPreviewId;
}

/** `LinkPreview` do contrato. */
function presentPreview(preview) {
  return {
    id: preview.id,
    url: preview.url,
    title: preview.title,
    description: preview.description,
    siteName: preview.siteName,
    hasImage: preview.hasImage,
  };
}

/** `createLinkPreview`, depois da conferência de quem pede: `LinkPreviewResult`. */
export function createMockLinkPreview(input, viewerId, now = Date.now()) {
  const { url, host } = readUrl(input?.url);
  const id = nextPreviewId();
  const expiresAt = new Date(now + MOCK_LINK_PREVIEW_TTL_MS).toISOString();

  if (!READY_HOSTS.has(host)) {
    previews.set(id, { id, url, requestedBy: viewerId, status: LINK_PREVIEW_STATUS.UNAVAILABLE, expiresAt });

    return { status: LINK_PREVIEW_STATUS.UNAVAILABLE, url };
  }

  const preview = {
    id,
    url,
    requestedBy: viewerId,
    status: LINK_PREVIEW_STATUS.READY,
    title: "Escala da semana",
    description: "Plantões de 8 a 14 de dezembro.",
    siteName: "Exemplo",
    hasImage: true,
    expiresAt,
    messageId: null,
  };
  previews.set(id, preview);

  return { status: LINK_PREVIEW_STATUS.READY, url, preview: presentPreview(preview), expiresAt };
}

/**
 * Liga a prévia à mensagem no envio, pelas conferências da pesquisa R9: de
 * quem envia, pronta, não vencida, não usada e do primeiro link do texto.
 * Devolve o `id` ligado ou `null`; a que não confere é ignorada, sem erro.
 */
export function attachMockLinkPreview(linkPreviewId, { messageId, authorId, body }, now = Date.now()) {
  const preview = linkPreviewId ? previews.get(linkPreviewId) : null;
  const usable =
    preview &&
    preview.requestedBy === authorId &&
    preview.status === LINK_PREVIEW_STATUS.READY &&
    !preview.messageId &&
    Date.parse(preview.expiresAt) > now &&
    preview.url === firstLink(body);

  if (!usable) return null;

  preview.messageId = messageId;

  return preview.id;
}

/**
 * A prévia da mensagem editada (SPEC-032, N12): `linkPreviewId` ausente
 * (`undefined`) mantém a atual se o primeiro link do texto novo é o dela;
 * `null` a tira; um `id` passa pelas conferências do envio. A que sai volta a
 * não ter mensagem e vence na hora. Devolve o `id` que fica ligado, ou `null`.
 */
export function editMockLinkPreview(currentId, linkPreviewId, { messageId, authorId, body }, now = Date.now()) {
  const current = currentId ? previews.get(currentId) : null;
  const keeps = current && current.url === firstLink(body);
  if (current && keeps && (linkPreviewId === undefined || linkPreviewId === current.id)) {
    return current.id;
  }

  if (current) {
    current.messageId = null;
    current.expiresAt = new Date(now).toISOString();
  }
  if (!linkPreviewId) return null;

  return attachMockLinkPreview(linkPreviewId, { messageId, authorId, body }, now);
}

/** `Message.linkPreview` da mensagem, ou `undefined`. */
export function linkPreviewOfMessage(linkPreviewId) {
  const preview = linkPreviewId ? previews.get(linkPreviewId) : null;

  return preview ? presentPreview(preview) : undefined;
}

/**
 * `getLinkPreviewImage`: a imagem de exemplo local, no formato de
 * `loadLinkPreviewImage`. Pendente, só para quem pediu; de uma mensagem, para
 * quem a vê (`canSeeMessage`). Os demais casos: HTTP 404
 * `LINK_PREVIEW_NOT_FOUND`, a mesma resposta para todos (ADR-019).
 */
export function mockLinkPreviewImage(linkPreviewId, viewerId, canSeeMessage) {
  const preview = previews.get(linkPreviewId);
  const visible =
    preview?.status === LINK_PREVIEW_STATUS.READY &&
    preview.hasImage &&
    (preview.messageId ? canSeeMessage(preview.messageId) : preview.requestedBy === viewerId);

  if (!visible) throw notFound();

  return { source: MOCK_IMAGE, cachePolicy: LINK_PREVIEW_IMAGE_CACHE_POLICY, release() {} };
}
