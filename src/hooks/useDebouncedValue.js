import { useEffect, useState } from "react";

/** `value` só depois de `delay` ms sem mudar, para não buscar a cada tecla. */
export default function useDebouncedValue(value, delay = 300) {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timeout = setTimeout(() => setDebounced(value), delay);

    return () => clearTimeout(timeout);
  }, [delay, value]);

  return debounced;
}
