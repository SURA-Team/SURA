import * as Network from "expo-network";
import { useCallback, useEffect, useState } from "react";
import { isOnline } from "@/services/network/network-service";

const RECHECK_INTERVAL_MS = 3000;

/**
 * Se o aparelho está conectado (frame 35.09). Confere ao abrir, acompanha a queda e a
 * volta da rede com a tela aberta e, quando está sem conexão, confere de novo a cada
 * poucos segundos, até a conexão voltar.
 * `markOffline` é chamado quando um envio não chega ao servidor. `recheck` confere o
 * aparelho na hora: serve a quem precisa separar a falta de rede do servidor que não
 * responde.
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
    let subscription = null;
    try {
      subscription = Network.addNetworkStateListener((state) => {
        setOnline(state?.isConnected !== false && state?.isInternetReachable !== false);
      });
    } catch {
      // Sem como escutar, ficam a conferência ao abrir e a falha do pedido.
      subscription = null;
    }

    return () => subscription?.remove?.();
  }, []);

  useEffect(() => {
    if (online) return undefined;

    const timer = setInterval(async () => {
      if (await isOnline()) setOnline(true);
    }, RECHECK_INTERVAL_MS);

    return () => clearInterval(timer);
  }, [online]);

  const markOffline = useCallback(() => setOnline(false), []);
  const recheck = useCallback(async () => setOnline(await isOnline()), []);

  return { online, markOffline, recheck };
}
