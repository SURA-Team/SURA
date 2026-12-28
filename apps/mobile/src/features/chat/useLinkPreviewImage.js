import { useCallback, useEffect, useState } from "react";
import { loadLinkPreviewImage } from "@/services/chat/chat-service";
import {
  hasRecentInteraction,
  subscribeUserInteraction,
} from "@/services/chat/realtime/user-activity";

// Imagem da prévia de link no balão e no campo de escrever (SPEC-032, lógica
// da T067 e da T069; pesquisa, R8; N10). Só a lógica: o cartão que a desenha
// é a T065, pelos frames CHAT 32.05 a 32.08.
//
// - Sem `hasImage`, nada é pedido, e `image` fica nulo (DEC-101 q2).
// - A mensagem que chegou pelo tempo real (`deferUntilInteraction`) só pede a
//   imagem com interação do colaborador dentro da janela de inatividade;
//   senão, espera a próxima (ADR-043, item 4): o pedido autenticado renova a
//   sessão.
// - A falha do pedido (no web, o HTTP 404 `LINK_PREVIEW_NOT_FOUND`) e o erro
//   do `Image` (no Android e no iOS, avisado por `markFailed`) deixam
//   `failed` verdadeiro e `image` nulo: a prévia fica sem a área da imagem
//   (DEC-101 q2).
// - Ao sair da tela ou trocar de prévia, `release` libera o endereço local do
//   web. Nada fica guardado no aparelho (DEC-017 q4).

/**
 * @param {{ id: string, hasImage?: boolean } | null | undefined} linkPreview
 * @param {{ deferUntilInteraction?: boolean, context?: object }} [options]
 * @returns {{ image: { source: object, cachePolicy: string } | null,
 *   failed: boolean, markFailed: () => void }}
 */
export default function useLinkPreviewImage(linkPreview, { deferUntilInteraction = false, context } = {}) {
  const id = linkPreview?.hasImage ? linkPreview.id : null;
  const [loaded, setLoaded] = useState({ id: null, image: null, failed: false });

  useEffect(() => {
    if (!id) return undefined;

    let active = true;
    let release = null;
    let unsubscribe = null;

    function load() {
      unsubscribe?.();
      unsubscribe = null;
      loadLinkPreviewImage(id, context).then(
        (image) => {
          if (!active) {
            image?.release?.();
            return;
          }
          release = image?.release ?? null;
          setLoaded({ id, image: { source: image.source, cachePolicy: image.cachePolicy }, failed: false });
        },
        () => {
          if (active) setLoaded({ id, image: null, failed: true });
        },
      );
    }

    if (!deferUntilInteraction || hasRecentInteraction()) load();
    else unsubscribe = subscribeUserInteraction(load);

    return () => {
      active = false;
      unsubscribe?.();
      release?.();
    };
  }, [context, deferUntilInteraction, id]);

  const markFailed = useCallback(() => {
    if (id) setLoaded({ id, image: null, failed: true });
  }, [id]);

  const current = loaded.id === id && id ? loaded : { image: null, failed: false };

  return { image: current.image, failed: current.failed, markFailed };
}
