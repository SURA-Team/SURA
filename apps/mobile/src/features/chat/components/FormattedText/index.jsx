import { Platform, StyleSheet, Text } from "react-native";
import * as WebBrowser from "expo-web-browser";
import { parse } from "@/features/chat/markdown";
import { MENTION_END, MENTION_START } from "@/features/chat/mention-model";
import { colors, fontVariants } from "@/theme";

// Só estes endereços abrem no navegador. O leitor de marcação já devolve só
// `http` e `https` em `href`; a conferência repetida aqui impede que outro
// esquema (`javascript:`, `data:`) chegue ao navegador (FR-003).
const SAFE_HREF = /^https?:\/\//i;

// O frame usa Roboto Mono, que o aplicativo não carrega: a fonte monoespaçada
// do sistema faz o papel até a fonte entrar em `src/app/_layout.jsx`.
const MONOSPACE = Platform.select({ ios: "Menlo", default: "monospace" });

export const FORMATTED_TEXT_TONES = Object.freeze({ OWN: "own", RECEIVED: "received" });

const UNORDERED_BULLET = "•";

export function isSafeHref(href) {
  return typeof href === "string" && SAFE_HREF.test(href);
}

export function openLink(href) {
  if (!isSafeHref(href)) return;
  WebBrowser.openBrowserAsync(href).catch(() => {});
}

function segmentStyle(segment, tone) {
  const marks = segment.marks ?? [];
  const bold = marks.includes("bold");
  const italic = marks.includes("italic");
  const decorations = [];
  if (segment.href) decorations.push("underline");
  if (marks.includes("strike")) decorations.push("line-through");

  const style = [
    bold && styles.bold,
    italic && styles.italic,
    decorations.length > 0 && { textDecorationLine: decorations.join(" ") },
    segment.href && tone !== FORMATTED_TEXT_TONES.OWN && styles.linkReceived,
    marks.includes("code") && [styles.code, tone === FORMATTED_TEXT_TONES.OWN ? styles.codeOwn : styles.codeReceived],
  ].filter(Boolean);

  return style.length > 0 ? style : undefined;
}

/**
 * Divide o texto do trecho nas menções marcadas por `markMentions` (SPEC-030):
 * o que fica entre `MENTION_START` e `MENTION_END` sai em destaque. `state`
 * guarda se a menção abriu num trecho e fecha no seguinte.
 */
function withMentions(text, tone, keyPrefix, state) {
  if (!text.includes(MENTION_START) && !text.includes(MENTION_END)) {
    return state.inMention ? <Text style={mentionStyle(tone)}>{text}</Text> : text;
  }

  const parts = [];
  let buffer = "";
  const flush = (index) => {
    if (!buffer) return;
    parts.push(
      state.inMention ? (
        <Text key={`${keyPrefix}-m${index}`} style={mentionStyle(tone)}>
          {buffer}
        </Text>
      ) : (
        buffer
      ),
    );
    buffer = "";
  };
  Array.from(text).forEach((char, index) => {
    if (char === MENTION_START || char === MENTION_END) {
      flush(index);
      state.inMention = char === MENTION_START;
    } else {
      buffer += char;
    }
  });
  flush(text.length);

  return parts;
}

function mentionStyle(tone) {
  return [styles.mention, tone === FORMATTED_TEXT_TONES.OWN ? styles.mentionOwn : styles.mentionReceived];
}

function renderSegments(segments, tone, keyPrefix, state = { inMention: false }) {
  return segments.map((segment, index) => {
    const key = `${keyPrefix}-${index}`;
    const style = segmentStyle(segment, tone);
    const content = withMentions(segment.text, tone, key, state);

    if (segment.href && isSafeHref(segment.href)) {
      return (
        <Text
          accessibilityHint="Abre o endereço no navegador"
          accessibilityRole="link"
          key={key}
          onPress={() => openLink(segment.href)}
          style={style}
        >
          {content}
        </Text>
      );
    }

    return (
      <Text key={key} style={style}>
        {content}
      </Text>
    );
  });
}

function renderBlock(block, tone, index) {
  const key = `b${index}`;

  if (block.type === "codeBlock") {
    return (
      <Text key={key} style={[styles.code, tone === FORMATTED_TEXT_TONES.OWN ? styles.codeOwn : styles.codeReceived]}>
        {block.text}
      </Text>
    );
  }

  if (block.type === "listItem") {
    const marker = block.ordered ? block.marker : UNORDERED_BULLET;
    return (
      <Text key={key}>
        {`${marker} `}
        {renderSegments(block.segments, tone, key)}
      </Text>
    );
  }

  return <Text key={key}>{renderSegments(block.segments, tone, key)}</Text>;
}

/**
 * Texto da mensagem com a marcação do MVP desenhada (SPEC-032, T024; CHAT
 * 32.01): negrito, itálico, tachado, código em fonte monoespaçada, listas com
 * marcador e links sublinhados, que abrem no navegador por
 * `WebBrowser.openBrowserAsync` (só `http` e `https`).
 *
 * Tudo é `Text` aninhado, a partir dos trechos de `parse`: nada do texto vira
 * HTML nem é executado (FR-003). Marcação fora do MVP e marcação que não fecha
 * aparecem como foram escritas (cenários 1.4 e 1.5).
 *
 * @param {object} props
 * @param {string} props.text texto como foi escrito, com a marcação.
 * @param {"own" | "received"} [props.tone] balão enviado ou recebido.
 * @param {import("react-native").StyleProp<import("react-native").TextStyle>} [props.style]
 *   estilo de base (fonte, tamanho e cor do balão).
 *
 * SPEC-030 (T039): o texto pode vir de `markMentions`, com as menções entre
 * marcas de uso privado; elas saem em destaque e as marcas não aparecem.
 */
export default function FormattedText({ text, tone = FORMATTED_TEXT_TONES.RECEIVED, style, ...props }) {
  const blocks = parse(text);
  const children = [];

  blocks.forEach((block, index) => {
    if (index > 0) children.push("\n");
    children.push(renderBlock(block, tone, index));
  });

  return (
    <Text style={style} {...props}>
      {children}
    </Text>
  );
}

const styles = StyleSheet.create({
  bold: { ...fontVariants.inter.bold },
  italic: { fontStyle: "italic" },
  code: { fontFamily: MONOSPACE },
  // Código: no balão recebido, vermelho 700; no enviado, branco, na fonte
  // monoespaçada (CHAT 32.01 e 32.10).
  codeReceived: { color: colors.palette.red[700] },
  codeOwn: { color: colors.text.onBrand },
  // Link no balão recebido: primário 600, sublinhado (CHAT 32.10). No enviado,
  // fica na cor do texto do balão, sublinhado.
  linkReceived: { color: colors.palette.primary[600] },
  // Menção: primário 600 e seminegrito no balão recebido (CHAT 30.08); no
  // enviado, na cor do texto do balão, em seminegrito.
  mention: { ...fontVariants.inter.semiBold },
  mentionReceived: { color: colors.palette.primary[600] },
  mentionOwn: { color: colors.text.onBrand },
});
