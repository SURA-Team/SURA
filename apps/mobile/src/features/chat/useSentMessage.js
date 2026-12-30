import { useEffect, useEffectEvent, useRef } from "react";

/**
 * Chama `onSent` quando entra uma mensagem nova entre as pendentes: é a que a
 * pessoa acabou de enviar, e a lista vai até ela (AJUSTE-039). A que já estava
 * pendente, como a que falhou e vai de novo, não conta.
 *
 * @param {{ clientMessageId: string }[]} pending
 * @param {() => void} onSent
 */
export default function useSentMessage(pending, onSent) {
  const knownRef = useRef(pending);
  const handleSent = useEffectEvent(onSent);

  useEffect(() => {
    const known = new Set(knownRef.current.map((item) => item.clientMessageId));
    knownRef.current = pending;
    if (pending.some((item) => !known.has(item.clientMessageId))) handleSent();
  }, [pending]);
}
