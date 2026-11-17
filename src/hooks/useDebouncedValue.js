import { useEffect, useState } from "react";

/**
 * `value` só depois de `delay` ms sem mudar, para não buscar a cada tecla.
 *
 * `isImmediate(value)`, opcional, devolve `true` para os valores que valem na
 * hora, sem esperar o intervalo. Por exemplo, a busca vazia depois de "Limpar
 * busca", que não pode mostrar por um instante o resultado da busca anterior.
 */
export default function useDebouncedValue(value, delay = 300, { isImmediate } = {}) {
  const [debounced, setDebounced] = useState(value);
  const immediate = isImmediate ? isImmediate(value) : false;

  // Ajuste durante a renderização: o valor imediato passa a ser o guardado, para
  // que a próxima digitação não volte, por um instante, ao valor anterior.
  if (immediate && debounced !== value) setDebounced(value);

  useEffect(() => {
    if (immediate) return undefined;

    const timeout = setTimeout(() => setDebounced(value), delay);

    return () => clearTimeout(timeout);
  }, [delay, immediate, value]);

  return immediate ? value : debounced;
}
