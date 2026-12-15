import { Image } from "expo-image";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import useLinkPreviewImage from "@/features/chat/useLinkPreviewImage";
import { colors, fontVariants } from "@/theme";

// Cartão da prévia de link (SPEC-032, T065 e T069), pelos frames do WIREFRAME:
//
// - campo de escrever, carregando (CHAT 32.05, nó 2903:5042): área da imagem
//   e três linhas em esqueleto, com o "x" de remover;
// - campo de escrever, antes do envio (CHAT 32.06, nó 2903:5139): miniatura de
//   56 pontos, título e descrição numa linha cada, nome do site e o botão
//   redondo de remover;
// - balão enviado (CHAT 32.07, nó 2903:5232): imagem de 120 pontos no alto,
//   depois título, descrição e nome do site.
//
// Sem `hasImage`, ou com a imagem que não carrega (404 ou erro do `Image`), o
// mesmo cartão sem a área da imagem, com título, descrição e nome do site
// (DEC-101 q2). A imagem vem só do `chat-api` (`useLinkPreviewImage`), nunca
// do site (ADR-051, item 1), e fica só na memória (DEC-017 q4). Enquanto ela
// carrega, a área mostra o ícone de imagem, como no frame.
//
// Balão recebido (CHAT 32.10, nó 6001:648): fundo marrom 100, borda cinza
// 200, título cinza 900, descrição e site cinza 600; enviado, primário 700.
//
// Respostas da UX/UI de 2026-12-15 (tarefa do Suricato 7d5927e6): no campo de
// escrever e no balão, o título e a descrição vão até 2 linhas e o site até 1,
// com reticências (032-9); no balão, tocar no cartão abre o link, como tocar
// no link do texto (`onPress`, 032-8).

export const LINK_PREVIEW_CARD_VARIANTS = Object.freeze({
  COMPOSER: "composer",
  BUBBLE: "bubble",
});

export const LINK_PREVIEW_CARD_TONES = Object.freeze({ OWN: "own", RECEIVED: "received" });

export const LINK_PREVIEW_LOADING_LABEL = "Carregando a prévia do link";
export const LINK_PREVIEW_REMOVE_LABEL = "Remover prévia";

const THUMBNAIL_SIZE = 56;
const BUBBLE_IMAGE_HEIGHT = 120;
const REMOVE_SIZE = 28;
/** Linhas do título, da descrição e do site, com reticências (032-9). */
export const LINK_PREVIEW_LINES = Object.freeze({ title: 2, description: 2, site: 1 });

// Área de toque de 44 pontos em volta do botão de 28 (CHAT 32.06).
const REMOVE_HIT_SLOP = (44 - REMOVE_SIZE) / 2;

/** Descrição para o leitor de tela: título, descrição e site. */
export function linkPreviewLabel(preview) {
  return ["Prévia do link", preview?.title, preview?.description, preview?.siteName]
    .map((part) => (typeof part === "string" ? part.trim() : ""))
    .filter(Boolean)
    .join(". ");
}

function RemoveButton({ onRemove, bare }) {
  return (
    <Pressable
      accessibilityLabel={LINK_PREVIEW_REMOVE_LABEL}
      accessibilityRole="button"
      hitSlop={bare ? 12 : REMOVE_HIT_SLOP}
      onPress={onRemove}
      style={bare ? styles.removeBare : styles.remove}
    >
      <Icon color={colors.palette.grey[500]} name="x" size={bare ? 20 : 16} />
    </Pressable>
  );
}

function LoadingCard({ onRemove }) {
  return (
    <View style={[styles.composerCard]}>
      <View
        accessibilityLabel={LINK_PREVIEW_LOADING_LABEL}
        accessibilityRole="progressbar"
        accessible
        style={styles.loadingContent}
      >
        <View style={[styles.skeleton, styles.skeletonThumbnail]} />
        <View style={styles.loadingColumn}>
          <View style={[styles.skeleton, styles.skeletonTitle]} />
          <View style={[styles.skeleton, styles.skeletonLine]} />
          <View style={[styles.skeleton, styles.skeletonShort]} />
        </View>
      </View>
      {onRemove ? <RemoveButton bare onRemove={onRemove} /> : null}
    </View>
  );
}

/**
 * @param {object} props
 * @param {"composer" | "bubble"} props.variant
 * @param {{ id: string, title?: string, description?: string, siteName?: string,
 *   hasImage?: boolean } | null} [props.preview]
 * @param {boolean} [props.loading] só no campo de escrever (CHAT 32.05).
 * @param {() => void} [props.onRemove] só no campo de escrever.
 * @param {"own" | "received"} [props.tone] só no balão.
 * @param {() => void} [props.onPress] só no balão: abre o link.
 * @param {boolean} [props.deferImageUntilInteraction] mensagem que chegou pelo
 *   tempo real (N10).
 * @param {object} [props.context] quem pergunta, só para o mock.
 */
export default function LinkPreviewCard({
  variant,
  preview,
  loading = false,
  onRemove,
  tone = LINK_PREVIEW_CARD_TONES.OWN,
  deferImageUntilInteraction = false,
  context,
  onPress,
}) {
  const { image, failed, markFailed } = useLinkPreviewImage(loading ? null : preview, {
    deferUntilInteraction: deferImageUntilInteraction,
    context,
  });

  if (variant === LINK_PREVIEW_CARD_VARIANTS.COMPOSER && loading) {
    return <LoadingCard onRemove={onRemove} />;
  }
  if (!preview) return null;

  const showsImageArea = Boolean(preview.hasImage) && !failed;
  const label = linkPreviewLabel(preview);

  if (variant === LINK_PREVIEW_CARD_VARIANTS.COMPOSER) {
    return (
      <View style={styles.composerCard}>
        <View accessibilityLabel={label} accessible style={styles.composerContent}>
          {showsImageArea ? (
            <View style={styles.thumbnail} testID="link-preview-image-area">
              {image ? (
                <Image
                  accessible={false}
                  cachePolicy={image.cachePolicy}
                  contentFit="cover"
                  onError={markFailed}
                  source={image.source}
                  style={StyleSheet.absoluteFill}
                />
              ) : (
                <Icon color={colors.palette.primary[600]} name="image" size={20} />
              )}
            </View>
          ) : null}
          <View style={styles.composerColumn}>
            {preview.title ? (
              <Text numberOfLines={LINK_PREVIEW_LINES.title} style={styles.composerTitle}>
                {preview.title}
              </Text>
            ) : null}
            {preview.description ? (
              <Text numberOfLines={LINK_PREVIEW_LINES.description} style={styles.composerDescription}>
                {preview.description}
              </Text>
            ) : null}
            {preview.siteName ? (
              <Text numberOfLines={LINK_PREVIEW_LINES.site} style={styles.composerSite}>
                {preview.siteName}
              </Text>
            ) : null}
          </View>
        </View>
        {onRemove ? <RemoveButton onRemove={onRemove} /> : null}
      </View>
    );
  }

  const own = tone !== LINK_PREVIEW_CARD_TONES.RECEIVED;

  return (
    <Pressable
      accessibilityHint={onPress ? "Abre o endereço no navegador" : undefined}
      accessibilityLabel={label}
      accessibilityRole={onPress ? "link" : undefined}
      accessible
      disabled={!onPress}
      onPress={onPress}
      style={[styles.bubbleCard, own ? styles.bubbleCardOwn : styles.bubbleCardReceived]}
      testID="link-preview-card"
    >
      {showsImageArea ? (
        <View
          style={[styles.bubbleImage, own ? styles.bubbleImageOwn : styles.bubbleImageReceived]}
          testID="link-preview-image-area"
        >
          {image ? (
            <Image
              accessible={false}
              cachePolicy={image.cachePolicy}
              contentFit="cover"
              onError={markFailed}
              source={image.source}
              style={StyleSheet.absoluteFill}
            />
          ) : (
            <Icon
              color={own ? colors.palette.primary[300] : colors.palette.primary[600]}
              name="image"
              size={32}
            />
          )}
        </View>
      ) : null}
      <View style={styles.bubbleColumn}>
        {preview.title ? (
          <Text
            numberOfLines={LINK_PREVIEW_LINES.title}
            style={[styles.bubbleTitle, own ? styles.bubbleTitleOwn : styles.bubbleTitleReceived]}
          >
            {preview.title}
          </Text>
        ) : null}
        {preview.description ? (
          <Text
            numberOfLines={LINK_PREVIEW_LINES.description}
            style={[styles.bubbleDescription, own ? styles.bubbleDescriptionOwn : styles.bubbleDescriptionReceived]}
          >
            {preview.description}
          </Text>
        ) : null}
        {preview.siteName ? (
          <Text
            numberOfLines={LINK_PREVIEW_LINES.site}
            style={[styles.bubbleSite, own ? styles.bubbleSiteOwn : styles.bubbleSiteReceived]}
          >
            {preview.siteName}
          </Text>
        ) : null}
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  // Campo de escrever (CHAT 32.05 e 32.06).
  composerCard: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    padding: 10,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.brown[100],
    overflow: "hidden",
  },
  composerContent: { flex: 1, flexDirection: "row", alignItems: "center", gap: 10 },
  thumbnail: {
    width: THUMBNAIL_SIZE,
    height: THUMBNAIL_SIZE,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 8,
    backgroundColor: colors.palette.primary[100],
    overflow: "hidden",
  },
  composerColumn: { flex: 1, gap: 2, minWidth: 0 },
  composerTitle: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  composerDescription: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  composerSite: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
  remove: {
    width: REMOVE_SIZE,
    height: REMOVE_SIZE,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: REMOVE_SIZE / 2,
    backgroundColor: colors.surface.default,
  },
  removeBare: { alignItems: "center", justifyContent: "center" },
  // Carregando (CHAT 32.05).
  loadingContent: { flex: 1, flexDirection: "row", alignItems: "center", gap: 10 },
  loadingColumn: { flex: 1, gap: 6, minWidth: 0 },
  skeleton: { borderRadius: 6, backgroundColor: colors.palette.grey[200] },
  skeletonThumbnail: { width: THUMBNAIL_SIZE, height: THUMBNAIL_SIZE, borderRadius: 8 },
  skeletonTitle: { width: 180, maxWidth: "100%", height: 12 },
  skeletonLine: { width: 220, maxWidth: "100%", height: 10 },
  skeletonShort: { width: 120, maxWidth: "100%", height: 10 },
  // Balão (CHAT 32.07).
  bubbleCard: { alignSelf: "stretch", borderRadius: 12, overflow: "hidden" },
  bubbleCardOwn: { backgroundColor: colors.palette.primary[700] },
  bubbleCardReceived: {
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.brown[100],
  },
  bubbleImage: {
    height: BUBBLE_IMAGE_HEIGHT,
    alignItems: "center",
    justifyContent: "center",
    overflow: "hidden",
  },
  bubbleImageOwn: { backgroundColor: colors.palette.primary[800] },
  bubbleImageReceived: { backgroundColor: colors.palette.primary[100] },
  bubbleColumn: { gap: 2, paddingHorizontal: 10, paddingVertical: 8 },
  bubbleTitle: { fontSize: 13, lineHeight: 19, ...fontVariants.inter.semiBold },
  bubbleTitleOwn: { color: colors.text.onBrand },
  bubbleTitleReceived: { color: colors.palette.grey[900] },
  bubbleDescription: { fontSize: 13, lineHeight: 19, ...fontVariants.inter.regular },
  bubbleDescriptionOwn: { color: colors.palette.primary[100] },
  bubbleDescriptionReceived: { color: colors.palette.grey[600] },
  bubbleSite: { fontSize: 11, lineHeight: 16, ...fontVariants.inter.medium },
  bubbleSiteOwn: { color: colors.palette.primary[200] },
  bubbleSiteReceived: { color: colors.palette.grey[600] },
});
