import { StyleSheet, View } from "react-native";
import Button, {
  BUTTON_DISABLED_APPEARANCES,
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import { colors, fontVariants } from "@/theme";

/** "Salvar alterações (2)", ou "Salvar alterações" sem mudanças (FR-003 da SPEC-008). */
export function saveChangesLabel(changesCount) {
  return changesCount > 0 ? `Salvar alterações (${changesCount})` : "Salvar alterações";
}

// VINC 08.19 e 08.40 (D16 da SPEC-008).
export const RELOAD_AND_REVIEW_LABEL = "Atualizar e revisar";

/**
 * "Cancelar" e o salvar de uma seleção de Vínculos (seção 5.2 da
 * Especificação de UX/UI — Vínculos). Durante a gravação, o salvar mostra
 * "Salvando…" e fica bloqueado (VINC 08.09). Depois de um HTTP 412, vira
 * "Atualizar e revisar" (VINC 08.19 e 08.40).
 *
 * Com `fixed`, é a barra de ação fixa das seleções (VINC 08.06, 08.29 e 08.50;
 * D2 da pesquisa da SPEC-008): a tela a renderiza fora da área de
 * rolagem, "Cancelar" é um botão de texto e, com `changesCount`, o salvar
 * mostra "Salvar alterações (N)" e fica desabilitado, em cinza, com N = 0. Sem
 * `fixed`, fica dentro de um bloco, como o "Salvar perfil" do bloco de perfis.
 */
export default function SelectionActions({
  saveLabel,
  changesCount,
  onCancel,
  onSave,
  onReload,
  isSaving = false,
  isConflict = false,
  saveDisabled = false,
  fixed = false,
}) {
  const hasCount = typeof changesCount === "number";
  const label = saveLabel ?? (hasCount ? saveChangesLabel(changesCount) : "Salvar");
  const disabled = saveDisabled || isSaving || (hasCount && changesCount === 0);

  const actions = (
    <View style={styles.actions}>
      <Button
        buttonStyle={fixed ? BUTTON_STYLES.CLEAR : BUTTON_STYLES.OUTLINE}
        disabled={isSaving}
        label="Cancelar"
        onPress={onCancel}
        size={BUTTON_SIZES.LARGE}
        style={fixed ? styles.cancelFixed : styles.button}
        textStyle={fixed ? styles.fixedText : undefined}
      />
      {isConflict ? (
        <Button
          label={RELOAD_AND_REVIEW_LABEL}
          onPress={onReload}
          size={BUTTON_SIZES.LARGE}
          style={fixed ? styles.saveFixed : styles.button}
          textStyle={fixed ? styles.fixedText : undefined}
        />
      ) : (
        <Button
          disabled={disabled}
          // Durante a gravação, o botão continua roxo, com o indicador girando.
          disabledAppearance={
            fixed && !isSaving
              ? BUTTON_DISABLED_APPEARANCES.NEUTRAL
              : BUTTON_DISABLED_APPEARANCES.FADED
          }
          label={label}
          loading={isSaving}
          loadingLabel="Salvando…"
          onPress={onSave}
          size={BUTTON_SIZES.LARGE}
          style={fixed ? styles.saveFixed : styles.button}
          textStyle={fixed ? styles.fixedText : undefined}
        />
      )}
    </View>
  );

  if (!fixed) return actions;

  // A área segura inferior fica com o layout, como na barra de `app/properties/index.jsx`.
  return (
    <View style={styles.actionBar} testID="selection-action-bar">
      <View style={styles.actionBarContent}>{actions}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  actions: { flexDirection: "row", alignItems: "center", gap: 12 },
  button: { flex: 1, borderRadius: 8 },
  // Barra fixa (VINC 08.06, 08.29 e 08.50): "Cancelar" só com a largura do texto
  // e o salvar com o resto, raio 12, em Inter seminegrito de 16 px.
  cancelFixed: { paddingHorizontal: 11 },
  saveFixed: { flex: 1, borderRadius: 12 },
  fixedText: { ...fontVariants.inter.semiBold, fontSize: 16 },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -4 },
    shadowOpacity: 0.08,
    shadowRadius: 16,
    elevation: 8,
  },
  actionBarContent: { width: "100%", maxWidth: 720, alignSelf: "center" },
});
