import { MESSAGE_KIND } from "@/services/chat/message-change-types";

/**
 * Figurinhas do pacote fixo do S.U.R.A. (SPEC-030, história 4; pesquisa R6;
 * plano, N8; DEC-008 q3 e DEC-089 q2).
 *
 * Um grupo só, sem categorias: os 8 componentes da seção "Pacote de figurinhas
 * do S.U.R.A." do Figma, na ordem da grade do CHAT 30.03. O PNG é do
 * aplicativo (`assets/stickers/`, exportado em 3x, com a sombra do
 * componente); o servidor guarda só o id e recusa o que não é da lista. Os ids
 * `sura-01` a `sura-08` são os provisórios do contrato (`StickerId`).
 *
 * Não há figurinha própria no MVP (cenário 4.3): a lista é fechada.
 */
export const STICKERS = Object.freeze([
  {
    id: "sura-01",
    name: "Bom trabalho!",
    source: require("../../../assets/stickers/figurinha-bom-trabalho.png"),
  },
  {
    id: "sura-02",
    name: "Obrigado!",
    source: require("../../../assets/stickers/figurinha-obrigado.png"),
  },
  {
    id: "sura-03",
    name: "Bem-vindo!",
    source: require("../../../assets/stickers/figurinha-bem-vindo.png"),
  },
  {
    id: "sura-04",
    name: "Parabéns!",
    source: require("../../../assets/stickers/figurinha-parabens.png"),
  },
  {
    id: "sura-05",
    name: "Estou a caminho",
    source: require("../../../assets/stickers/figurinha-estou-a-caminho.png"),
  },
  {
    id: "sura-06",
    name: "Café?",
    source: require("../../../assets/stickers/figurinha-cafe.png"),
  },
  {
    id: "sura-07",
    name: "Hóspede chegou",
    source: require("../../../assets/stickers/figurinha-hospede-chegou.png"),
  },
  {
    id: "sura-08",
    name: "Tudo certo",
    source: require("../../../assets/stickers/figurinha-tudo-certo.png"),
  },
]);

/** Texto da figurinha na prévia da lista e na citação (plano, pendência 6 da PO). */
export const STICKER_PREVIEW_TEXT = "Figurinha";

const BY_ID = new Map(STICKERS.map((sticker) => [sticker.id, sticker]));

/** A figurinha do id, ou `null` fora do pacote (versão nova com figurinha a mais). */
export function stickerOf(id) {
  return BY_ID.get(id) ?? null;
}

/** A mensagem é figurinha (`kind: sticker`) e não foi excluída. */
export function isStickerMessage(message) {
  return message?.kind === MESSAGE_KIND.STICKER && !message?.deletion;
}

/** A figurinha da mensagem (`Message.sticker.id`), ou `null`. */
export function stickerOfMessage(message) {
  return isStickerMessage(message) ? stickerOf(message.sticker?.id) : null;
}
