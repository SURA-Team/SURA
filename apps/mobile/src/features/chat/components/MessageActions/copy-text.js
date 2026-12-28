import { setStringAsync } from "expo-clipboard";
import { blockPlainText, parse } from "@/features/chat/markdown";

// O balão mostra os itens da lista com este marcador; os numerados já têm o número.
function copiedBlock(block) {
  const text = blockPlainText(block);

  return block.type === "listItem" && !block.ordered ? `• ${text}` : text;
}

/**
 * O texto da mensagem como aparece no balão, sem os símbolos da formatação, ou ""
 * quando ela não tem texto, como a figurinha.
 */
export function copyTextOf(message) {
  return parse(message?.body).map(copiedBlock).join("\n").trim();
}

/** Põe o texto da mensagem na área de transferência do aparelho (CHAT 30.01). */
export async function copyMessageText(message) {
  await setStringAsync(copyTextOf(message));
}
