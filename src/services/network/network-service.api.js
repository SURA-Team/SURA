import * as Network from "expo-network";

/** Verifica a conexão do aparelho antes de enviar o refresh token. */
export async function isOnline() {
  try {
    const state = await Network.getNetworkStateAsync();
    return state.isConnected !== false && state.isInternetReachable !== false;
  } catch {
    // Sem como verificar, a renovação segue; uma falha de rede depois do envio
    // cai no estado 4.6 da retomada.
    return true;
  }
}
