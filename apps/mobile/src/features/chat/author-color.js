import { colors } from "@/theme";

// Cor do nome do autor nos balões do grupo e do canal (SPEC-031; CHAT 31.10 e
// 31.16; Suricato 65f14020, 031-12). Os frames usam três cores, uma por pessoa:
// primary 600 (Carlos Pereira), yellow 800 (Bruno Alves) e green 700 (Ana
// Souza). A cor de cada pessoa sai de um hash estável do id dela, e não do
// nome, que pode mudar.
export const AUTHOR_COLORS = Object.freeze([
  colors.palette.primary[600],
  colors.palette.yellow[800],
  colors.palette.green[700],
]);

/** A cor do nome do autor: a mesma pessoa tem sempre a mesma cor. */
export function authorColorOf(authorId) {
  let hash = 0;
  for (const char of String(authorId ?? "")) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;

  return AUTHOR_COLORS[hash % AUTHOR_COLORS.length];
}
