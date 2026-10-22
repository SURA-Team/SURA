import { StyleSheet, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";

/**
 * "Cancelar" e "Salvar" de uma seleção de Vínculos (seção 5.2 da
 * especificação). Durante a gravação, "Salvar" mostra "Enviando…" e fica
 * bloqueado. Depois de um HTTP 412, "Salvar" vira "Recarregar" (seção 5.4).
 */
export default function SelectionActions({
  saveLabel = "Salvar",
  onCancel,
  onSave,
  onReload,
  isSaving = false,
  isConflict = false,
  saveDisabled = false,
}) {
  return (
    <View style={styles.actions}>
      <Button
        buttonStyle={BUTTON_STYLES.OUTLINE}
        disabled={isSaving}
        label="Cancelar"
        onPress={onCancel}
        size={BUTTON_SIZES.LARGE}
        style={styles.button}
      />
      {isConflict ? (
        <Button
          label="Recarregar"
          onPress={onReload}
          size={BUTTON_SIZES.LARGE}
          style={styles.button}
        />
      ) : (
        <Button
          disabled={saveDisabled || isSaving}
          label={saveLabel}
          loading={isSaving}
          loadingLabel="Enviando…"
          onPress={onSave}
          size={BUTTON_SIZES.LARGE}
          style={styles.button}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  actions: { flexDirection: "row", gap: 12 },
  button: { flex: 1, borderRadius: 8 },
});
