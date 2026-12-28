import { setStringAsync } from "expo-clipboard";
import { plainText } from "@/features/chat/markdown";

/**
 * O texto da mensagem como aparece no balão, sem os símbolos da formatação, ou ""
 * quando ela não tem texto, como a figurinha.
 */
export function copyTextOf(message) {
  return plainText(message?.body ?? "").trim();
}

/** Põe o texto da mensagem na área de transferência do aparelho (CHAT 30.01). */
export async function copyMessageText(message) {
  await setStringAsync(copyTextOf(message));
}
