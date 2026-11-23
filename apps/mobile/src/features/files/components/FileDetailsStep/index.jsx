import { StyleSheet, Text, View } from "react-native";
import TextField from "@/components/ui/TextField";
import FileUploadAlert from "@/features/files/components/FileUploadAlert";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Etapa "Detalhes" do envio (ARQ 02.2 e 02.7). Os frames pedem só o nome; os
 * demais detalhes do Mapa do Módulo dependem do item `INV-001`.
 *
 * @param {string} [stepError] recusa do servidor sem campo identificado.
 */
export default function FileDetailsStep({ name, nameError, stepError, onNameChange }) {
  return (
    <View style={styles.card}>
      <View style={styles.heading}>
        <Text style={styles.title}>Detalhes do arquivo</Text>
        <Text style={styles.subtitle}>Informe o nome do arquivo.</Text>
      </View>

      {stepError ? <FileUploadAlert title={stepError} /> : null}

      <TextField
        autoCapitalize="sentences"
        error={nameError}
        label="Nome do arquivo"
        onChangeText={onNameChange}
        placeholder="Ex.: Fachada Hotel Batel"
        returnKeyType="done"
        value={name}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 16,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  heading: { gap: 4 },
  title: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  subtitle: { ...typography.p, ...fontVariants.inter.regular, color: colors.text.secondary },
});
