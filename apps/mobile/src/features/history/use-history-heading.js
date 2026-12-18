import { useEffect, useState } from "react";

/**
 * De quem é o histórico, no subtítulo: o que a tela anterior passou na rota ou,
 * para quem chega direto, o lido por `loadHeading`. Sem resposta, `null`, e a tela
 * segue sem ele.
 *
 * @param {string | null} heading
 * @param {() => Promise<string | null>} loadHeading memorizada com `useCallback`.
 * @param {boolean} enabled sem a permissão do histórico, nada é consultado.
 */
export default function useHistoryHeading(heading, loadHeading, enabled) {
  const [loaded, setLoaded] = useState({ source: null, heading: null });

  useEffect(() => {
    if (heading || !enabled) return undefined;

    let isCurrent = true;
    loadHeading().then(
      (value) => {
        if (isCurrent) setLoaded({ source: loadHeading, heading: value });
      },
      () => {
        // Sem o nome, o subtítulo fica sem ele.
      },
    );

    return () => {
      isCurrent = false;
    };
  }, [enabled, heading, loadHeading]);

  return heading ?? (loaded.source === loadHeading ? loaded.heading : null);
}
