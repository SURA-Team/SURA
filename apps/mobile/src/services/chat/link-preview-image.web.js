import { apiRequest } from "../http/client";
import { LINK_PREVIEW_IMAGE_CACHE_POLICY, linkPreviewImagePath } from "./link-preview-image-route";

// Imagem da prévia de link no web (`getLinkPreviewImage`, SPEC-032, pesquisa
// R8). A imagem do navegador não aceita cabeçalho, então o aplicativo a busca
// pelo cliente HTTP autenticado e a mostra por um endereço local
// (`URL.createObjectURL`), liberado por `release` quando o balão sai da tela.
// O token nunca vai na URL, e nada fica guardado no aparelho (DEC-017 q4).

/**
 * `{ source, cachePolicy, release }`. Sem imagem (HTTP 404
 * `LINK_PREVIEW_NOT_FOUND`), a promessa falha com o `ApiRequestError`, e a
 * tela mostra a prévia sem ela (DEC-101 q2).
 */
export async function loadLinkPreviewImage(linkPreviewId) {
  const file = await apiRequest(linkPreviewImagePath(linkPreviewId), {
    authenticated: true,
    responseType: "file",
    accept: "image/jpeg",
  });
  const url = URL.createObjectURL(new Blob([file.bytes], { type: file.contentType ?? "image/jpeg" }));
  let released = false;

  return {
    source: { uri: url },
    cachePolicy: LINK_PREVIEW_IMAGE_CACHE_POLICY,
    release() {
      if (released) return;
      released = true;
      URL.revokeObjectURL(url);
    },
  };
}
