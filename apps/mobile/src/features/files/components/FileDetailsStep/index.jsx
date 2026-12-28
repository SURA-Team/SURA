import { Fragment } from "react";
import { StyleSheet, Text, View } from "react-native";
import TextField from "@/components/ui/TextField";
import { FileItemDivider } from "@/features/files/components/FileItemRow";
import FileUploadAlert, { UPLOAD_ALERT_TONES } from "@/features/files/components/FileUploadAlert";
import Icon from "@/components/ui/Icon";
import { isImageContentType } from "@/features/files/file-upload-model";
import { fileItemMeta, nameHint } from "@/features/files/file-upload-texts";
import { colors, fontVariants } from "@/theme";

/**
 * Etapa "Detalhes" do envio: o nome de cada arquivo, preenchido com o do
 * arquivo escolhido e editável (ARQ 01.03, 01.04, 01.10 e 01.11; FR-006).
 *
 * @param {Record<string, string>} nameErrors erro de nome por item.
 * @param {string} [stepError] recusa do servidor sem campo (ARQ 01.11).
 */
export default function FileDetailsStep({
  items,
  nameErrors = {},
  stepError,
  onNameChange,
  folderName,
}) {
  const isMultiple = items.length > 1;

  return (
    <View style={styles.card}>
      <Text style={styles.title}>{isMultiple ? "Nome de cada arquivo" : "Detalhes do arquivo"}</Text>
      <Text style={styles.subtitle}>
        {isMultiple
          ? "Confira o nome de cada arquivo. Ele aparece na lista e na busca."
          : "Informe o nome do arquivo."}
      </Text>

      {/* Pasta de destino, sem escolha: é a pasta onde o envio começou (SPEC-002,
          FR-021). O frame ainda não a desenha (`DEC-066` q3); até lá, segue a spec. */}
      {folderName ? (
        <Text accessibilityLabel={`Pasta de destino: ${folderName}`} style={styles.destination}>
          Pasta de destino: <Text style={styles.destinationName}>{folderName}</Text>
        </Text>
      ) : null}

      {stepError ? (
        <FileUploadAlert description={stepError} tone={UPLOAD_ALERT_TONES.DANGER} />
      ) : null}

      {items.map((item, index) => (
        <Fragment key={item.id}>
          {index > 0 ? <FileItemDivider /> : null}
          <View style={styles.item}>
            {isMultiple ? (
              <View style={styles.meta}>
                <View style={styles.thumb}>
                  <Icon
                    color={colors.brand.primary}
                    name={isImageContentType(item.file.contentType) ? "image" : "file-text"}
                    size={20}
                  />
                </View>
                <Text style={styles.metaText}>{fileItemMeta(item.file)}</Text>
              </View>
            ) : null}
            <TextField
              autoCapitalize="sentences"
              error={nameErrors[item.id]}
              hint={isMultiple ? undefined : nameHint(item.file)}
              inputStyle={styles.input}
              label={isMultiple ? `Nome do arquivo ${index + 1}` : "Nome do arquivo"}
              labelStyle={styles.label}
              onChangeText={(value) => onNameChange(item.id, value)}
              returnKeyType="done"
              value={item.name}
            />
          </View>
        </Fragment>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 14,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  subtitle: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  destination: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[700],
  },
  destinationName: { ...fontVariants.inter.semiBold, color: colors.text.primary },
  item: { gap: 14 },
  meta: { flexDirection: "row", alignItems: "center", gap: 10 },
  thumb: {
    width: 32,
    height: 32,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  metaText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  // Rótulo e caixa do campo como nos frames ARQ 01.03 e 01.04.
  label: { fontSize: 13, lineHeight: 19, letterSpacing: 0, color: colors.palette.grey[600] },
  input: { height: 51, borderRadius: 12 },
});
