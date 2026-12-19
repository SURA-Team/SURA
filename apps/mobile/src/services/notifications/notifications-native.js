import { Platform } from "react-native";

// Acesso único ao `expo-notifications` (SPEC-040, T051). O módulo só é
// carregado no Android e no iPhone, na primeira vez que alguém precisa dele: na
// web não há push (plano, "Plataforma alvo"), e as telas que não usam push não
// pagam o custo de carregá-lo.

let notificationsModule = null;

/** O `expo-notifications`, ou `null` na web. */
export function getNotificationsModule() {
  if (Platform.OS === "web") return null;
  if (!notificationsModule) notificationsModule = require("expo-notifications");
  return notificationsModule;
}
