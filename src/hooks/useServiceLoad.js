import { useFocusEffect } from "expo-router";
import { useCallback, useEffect, useState } from "react";

/**
 * Carrega o resultado de `fetcher` e ignora respostas que chegam depois de a
 * tela trocar de pedido ou sair.
 *
 * `isLoading` vale enquanto não há resposta para o `fetcher` atual ou para o
 * último `reload()`. Uma nova busca no foco (`onFocus`) mantém o que já estava
 * na tela até a resposta chegar.
 *
 * @param {() => Promise<any>} fetcher memorizado com `useCallback`: trocá-lo
 *   dispara um novo pedido.
 */
export default function useServiceLoad(fetcher, { enabled = true, onFocus = false } = {}) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState({ fetcher: null, attempt: -1, data: undefined, error: null });

  const run = useCallback(() => {
    if (!enabled) return undefined;

    let isActive = true;

    fetcher().then(
      (data) => {
        if (isActive) setResult({ fetcher, attempt, data, error: null });
      },
      (error) => {
        if (isActive) setResult((current) => ({ ...current, fetcher, attempt, error }));
      },
    );

    return () => {
      isActive = false;
    };
  }, [attempt, enabled, fetcher]);

  useFocusEffect(useCallback(() => (onFocus ? run() : undefined), [onFocus, run]));
  useEffect(() => (onFocus ? undefined : run()), [onFocus, run]);

  const reload = useCallback(() => setAttempt((current) => current + 1), []);

  return {
    data: result.data,
    error: result.error,
    isLoading: result.fetcher !== fetcher || result.attempt !== attempt,
    reload,
  };
}
