import { Image } from "expo-image";
import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import Loading from "@/components/ui/Loading";
import { colors, fontVariants, typography } from "@/theme";

export const PHOTO_FIELD_MODES = Object.freeze({
  // Cadastro: área tracejada, pré-visualização com nome e tamanho (PROP 02.4 e
  // 02.5 · Foto — Pré-visualização).
  CREATE: "create",
  // Edição: "Foto atual" ou "Nova foto" acima da imagem e ações uma embaixo da
  // outra (PROP 05.33, 05.44 e 05.47).
  EDIT: "edit",
});

// Ícone no lugar da foto que não carregou (PROP 05.33).
const EDIT_PLACEHOLDER_ICON_COLOR = "#A9A4EC";

/** "1,8 MB" ou "820 KB". */
export function formatFileSize(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return "";
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;

  return `${(bytes / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
}

function sourceKey(source) {
  return String(source.uri ?? source);
}

// A peça de cada foto montada. Numa peça nova, a foto some até carregar; na mesma, o
// `expo-image` mantém a de antes enquanto isso. Por isso a foto sozinha na tela continua na
// peça dela quando o endereço muda, como ao salvar, e, com duas, cada uma fica na sua.
function piecesFor(keys, pieces) {
  if (keys.length === 1 && pieces.length === 1) return [{ ...pieces[0], key: keys[0] }];

  const newId = Math.max(0, ...pieces.map(({ id }) => id)) + 1;
  return keys.map(
    (key, index) => pieces.find((piece) => piece.key === key) ?? { id: newId + index, key },
  );
}

function OutlineAction({ label, onPress, danger }) {
  return (
    <Button
      buttonStyle={BUTTON_STYLES.OUTLINE}
      label={label}
      onPress={onPress}
      size={BUTTON_SIZES.LARGE}
      style={[styles.outlineAction, danger && styles.dangerAction]}
      textStyle={danger && styles.dangerActionText}
    />
  );
}

/**
 * Foto com os estados dos wireframes de propriedade. Só cuida da aparência:
 * escolher, enviar e remover ficam com quem usa.
 *
 * @param {{ source: object, previousSource?: object, cachePolicy?: string,
 *   name?: string, sizeBytes?: number, isCurrent?: boolean }} [photo] foto à
 *   vista; `source` é a fonte do `Image` e `cachePolicy`, a do `expo-image`.
 *   `previousSource` é a foto que volta se o envio desta falhar.
 * @param {boolean} [isUploading] a foto escolhida está sendo enviada.
 * @param {{ title: string, message: string }} [error] falha ao escolher ou
 *   enviar. Com `photo`, é um aviso acima dela (PROP 05.45); sem, ocupa o lugar
 *   da foto (PROP 02.6 · Foto — Erro de envio).
 * @param {() => void} onPick abre a escolha da imagem.
 * @param {() => void} [onRemove] retira a foto.
 */
export default function PhotoField({
  mode = PHOTO_FIELD_MODES.CREATE,
  photo,
  isUploading = false,
  error,
  onPick,
  onRemove,
  description,
}) {
  const isEdit = mode === PHOTO_FIELD_MODES.EDIT;

  // A foto anterior continua montada, sem aparecer, até o envio da nova acabar:
  // sem cache, montá-la de novo precisaria de internet, que é o que costuma
  // faltar quando o envio falha. O `Map` junta as duas quando são a mesma imagem.
  const sources = new Map(
    [photo?.previousSource, photo?.source]
      .filter(Boolean)
      .map((source) => [sourceKey(source), source]),
  );
  const keys = [...sources.keys()];
  const [mountedPieces, setMountedPieces] = useState([]);
  const hasSamePieces =
    keys.length === mountedPieces.length &&
    keys.every((key, index) => key === mountedPieces[index].key);
  const pieces = hasSamePieces ? mountedPieces : piecesFor(keys, mountedPieces);
  if (!hasSamePieces) setMountedPieces(pieces);

  if (error && !photo) {
    return (
      <View style={styles.container}>
        <Pressable
          accessibilityLabel={`${error.title}. ${error.message}. Escolher outra foto`}
          accessibilityRole="button"
          onPress={onPick}
          style={[styles.dropZone, styles.dropZoneError]}
        >
          <Icon color={colors.wireframe.errorStrong} name="alert-circle" size={32} />
          <Text style={styles.dropTitle}>{error.title}</Text>
          <Text style={styles.dropHint}>{error.message}</Text>
        </Pressable>
        <OutlineAction label="Escolher outra foto" onPress={onPick} />
      </View>
    );
  }

  if (!photo) {
    if (isEdit) {
      return (
        <View style={styles.container}>
          <View style={styles.emptyEdit}>
            <Icon color={colors.palette.grey[400]} name="image" size={32} />
            <Text style={styles.emptyTitle}>Nenhuma foto adicionada</Text>
            <Text style={styles.emptyHint}>JPEG, PNG, WebP ou HEIC, até 10 MB</Text>
          </View>
          <OutlineAction label="Adicionar foto" onPress={onPick} />
        </View>
      );
    }

    // Bloco Foto da revisão do cadastro (PROP 05.52): o texto fica no bloco,
    // e aqui só a ação.
    return (
      <View style={styles.container}>
        <OutlineAction label="Adicionar foto" onPress={onPick} />
      </View>
    );
  }

  const errorNotice = error ? (
    <InlineNotice
      appearance={NOTICE_APPEARANCES.FRAME}
      message={error.message}
      title={error.title}
    />
  ) : null;

  const preview = (
    <View style={[styles.preview, isEdit ? styles.previewEdit : styles.previewCreate]}>
      {photo.source ? (
        pieces.map(({ id, key }) => {
          const source = sources.get(key);
          const isShown = source === photo.source;

          return (
            <Image
              key={id}
              accessibilityLabel={isShown ? description || "Foto da propriedade" : undefined}
              accessible={isShown}
              cachePolicy={photo.cachePolicy}
              contentFit="cover"
              source={source}
              style={[StyleSheet.absoluteFill, !isShown && styles.hiddenPhoto]}
            />
          );
        })
      ) : (
        <Icon
          color={isEdit ? EDIT_PLACEHOLDER_ICON_COLOR : colors.brand.primary}
          name="image"
          size={isEdit ? 32 : 40}
        />
      )}
      {isUploading ? (
        <View style={styles.uploading}>
          <Loading accessibilityLabel="Enviando foto" color={colors.text.onBrand} />
        </View>
      ) : null}
    </View>
  );

  const fileInfo = [photo.name, formatFileSize(photo.sizeBytes)].filter(Boolean).join(" · ");

  // Edição: "Substituir foto" com a foto atual (PROP 05.33) e "Trocar foto"
  // com a nova, que mostra o arquivo escolhido (PROP 05.44).
  if (isEdit) {
    return (
      <View style={styles.container}>
        {errorNotice}
        <Text style={styles.photoLabel}>{photo.isCurrent ? "Foto atual" : "Nova foto"}</Text>
        {preview}
        {!photo.isCurrent && fileInfo && !isUploading ? (
          <Text style={styles.fileInfo}>{fileInfo}</Text>
        ) : null}
        <View style={styles.actions}>
          <OutlineAction
            label={photo.isCurrent ? "Substituir foto" : "Trocar foto"}
            onPress={onPick}
          />
          <OutlineAction danger label="Remover foto" onPress={onRemove} />
        </View>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {errorNotice}
      {preview}
      {fileInfo && !isUploading ? (
        <View style={styles.fileRow}>
          <Icon color={colors.palette.green[700]} name="check" size={18} />
          <Text numberOfLines={1} style={styles.fileText}>
            {fileInfo}
          </Text>
        </View>
      ) : null}
      <OutlineAction label="Trocar foto" onPress={onPick} />
      <Pressable
        accessibilityRole="button"
        onPress={onRemove}
        style={({ pressed }) => [styles.removeText, pressed && styles.pressed]}
      >
        <Icon color={colors.wireframe.errorText} name="trash" size={18} />
        <Text style={styles.removeLabel}>Remover foto</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  dropZone: {
    padding: 16,
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    borderWidth: 1,
    borderStyle: "dashed",
    borderColor: colors.palette.grey[200],
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  dropZoneError: {
    borderColor: colors.wireframe.errorStrong,
    backgroundColor: colors.wireframe.errorSurface,
  },
  dropTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.deep,
    textAlign: "center",
  },
  dropHint: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
    textAlign: "center",
  },
  emptyEdit: {
    paddingVertical: 24,
    paddingHorizontal: 16,
    alignItems: "center",
    gap: 6,
    borderRadius: 12,
    backgroundColor: colors.palette.grey[100],
  },
  emptyTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[600],
    textAlign: "center",
  },
  emptyHint: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
    textAlign: "center",
  },
  preview: {
    width: "100%",
    alignItems: "center",
    justifyContent: "center",
    overflow: "hidden",
    borderRadius: 12,
    backgroundColor: colors.wireframe.photoPlaceholder,
  },
  previewCreate: { height: 180 },
  previewEdit: { height: 160, backgroundColor: colors.palette.primary[50] },
  hiddenPhoto: { opacity: 0 },
  photoLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  uploading: {
    ...StyleSheet.absoluteFillObject,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.overlay.modal,
  },
  fileRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  fileText: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: 16,
    color: colors.palette.grey[800],
  },
  fileInfo: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  actions: { gap: 12 },
  outlineAction: {
    paddingHorizontal: 16,
    backgroundColor: colors.surface.default,
  },
  dangerAction: { borderColor: colors.palette.red[700] },
  dangerActionText: { color: colors.palette.red[700] },
  removeText: {
    height: 40,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
  },
  removeLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 18,
    color: colors.wireframe.errorText,
  },
  pressed: { opacity: 0.8 },
});
