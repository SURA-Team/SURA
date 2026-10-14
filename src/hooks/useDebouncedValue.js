import { useEffect, useState } from "react";

/**
 * O valor depois de `delayMs` sem mudanças. Usado na busca das listas, para não
 * consultar o servidor a cada tecla.
 */
export default function useDebouncedValue(value, delayMs = 300) {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timeoutId = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timeoutId);
  }, [value, delayMs]);

  return debounced;
}
