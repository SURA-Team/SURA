import { API_PATH_PREFIX, getApiBaseUrl } from "../../config/env";
import { markAuthenticatedActivity } from "../auth/session-activity";
import { getAccessToken } from "../storage/token-storage";
import { LINK_PREVIEW_IMAGE_CACHE_POLICY, linkPreviewImagePath } from "./link-preview-image-route";

// Imagem da prévia de link no Android e no iOS (`getLinkPreviewImage`,
// SPEC-032, pesquisa R8). O `Image` do `expo-image` busca a rota do `chat-api`
// com o cabeçalho `Authorization`; o token nunca vai na URL, e o aparelho
// nunca acessa a imagem na origem (ADR-051, item 1). `cachePolicy: memory`
// mantém a imagem só na memória (DEC-017 q4). No web, `link-preview-image.web.js`.

/**
 * `{ source, cachePolicy, release }`. A imagem ausente (HTTP 404) aparece como
 * erro do `Image`, e a tela mostra a prévia sem ela (DEC-101 q2).
 */
export async function loadLinkPreviewImage(linkPreviewId) {
  const accessToken = await getAccessToken();
  // O pedido da imagem renova a janela de inatividade da sessão no servidor.
  markAuthenticatedActivity();

  return {
    source: {
      uri: `${getApiBaseUrl()}${API_PATH_PREFIX}${linkPreviewImagePath(linkPreviewId)}`,
      ...(accessToken ? { headers: { Authorization: `Bearer ${accessToken}` } } : {}),
    },
    cachePolicy: LINK_PREVIEW_IMAGE_CACHE_POLICY,
    release() {},
  };
}
