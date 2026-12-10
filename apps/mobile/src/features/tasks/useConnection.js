import { useCallback, useEffect, useState } from "react";
import { isOnline } from "@/services/network/network-service";

const RECHECK_INTERVAL_MS = 3000;

/**
 * Se o aparelho está conectado (frame 35.09). Confere ao abrir e, quando está
 * sem conexão, de novo a cada poucos segundos, até a conexão voltar.
 * `markOffline` é chamado quando um envio não chega ao servidor.
 */
export default function useConnection() {
  const [online, setOnline] = useState(true);

  useEffect(() => {
    let active = true;
    isOnline().then((value) => {
      if (active) setOnline(value);
    });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (online) return undefined;

    const timer = setInterval(async () => {
      if (await isOnline()) setOnline(true);
    }, RECHECK_INTERVAL_MS);

    return () => clearInterval(timer);
  }, [online]);

  const markOffline = useCallback(() => setOnline(false), []);

  return { online, markOffline };
}
