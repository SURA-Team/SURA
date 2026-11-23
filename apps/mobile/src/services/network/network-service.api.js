import * as Network from "expo-network";

export async function isOnline() {
  try {
    const state = await Network.getNetworkStateAsync();
    return state.isConnected !== false && state.isInternetReachable !== false;
  } catch {
    // Sem como verificar, segue como conectado.
    return true;
  }
}
