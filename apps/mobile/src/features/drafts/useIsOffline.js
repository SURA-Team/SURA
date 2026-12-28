import * as Network from "expo-network";
import { useEffect, useState } from "react";

function isOfflineState(state) {
  return state?.isConnected === false || state?.isInternetReachable === false;
}

/**
 * Indica se o aparelho está sem internet, para a faixa do PROP 14.10. Sem como
 * verificar, considera conectado: a faixa só aparece quando o sistema confirma
 * que não há conexão.
 */
export default function useIsOffline() {
  const [isOffline, setIsOffline] = useState(false);

  useEffect(() => {
    let isMounted = true;
    let subscription = null;

    Network.getNetworkStateAsync?.()
      .then((state) => {
        if (isMounted) setIsOffline(isOfflineState(state));
      })
      .catch(() => {});

    try {
      subscription = Network.addNetworkStateListener?.((state) => {
        if (isMounted) setIsOffline(isOfflineState(state));
      });
    } catch {
      subscription = null;
    }

    return () => {
      isMounted = false;
      subscription?.remove?.();
    };
  }, []);

  return isOffline;
}
