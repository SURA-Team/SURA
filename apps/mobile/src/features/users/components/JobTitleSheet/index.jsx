import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import BottomSheet from "@/components/ui/BottomSheet";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import { colors, fontVariants } from "@/theme";

/**
 * Escolha do cargo do convite (USR 15.20): os cargos ativos do setor, com
 * escolha única. Só "Confirmar" aplica; fechar a folha descarta o que foi
 * marcado.
 *
 * @param {{ label: string, value: string }[]} options cargos ativos do setor.
 * @param {string} [value] cargo já escolhido no formulário.
 * @param {string} [propertyName] sem a propriedade e o setor, o rótulo da lista
 *   não aparece, e a folha pede o setor primeiro.
 * @param {(value: string) => void} onConfirm
 */
export default function JobTitleSheet({
  visible,
  options,
  value,
  propertyName,
  sectorName,
  onConfirm,
  onClose,
}) {
  // `null` enquanto nada foi marcado nesta abertura: vale o do formulário.
  const [draft, setDraft] = useState(null);
  const selected = draft ?? value;
  const canConfirm = options.some((option) => option.value === selected);

  function handleClose() {
    setDraft(null);
    onClose();
  }

  function handleConfirm() {
    setDraft(null);
    onConfirm(selected);
  }

  return (
    <BottomSheet
      footer={
        <Button
          disabled={!canConfirm}
          label="Confirmar"
          onPress={handleConfirm}
          size={BUTTON_SIZES.LARGE}
          style={[styles.confirm, !canConfirm && styles.confirmDisabled]}
          textStyle={[styles.confirmText, !canConfirm && styles.confirmDisabledText]}
        />
      }
      onClose={handleClose}
      title="Cargo"
      visible={visible}
    >
      {options.length === 0 ? (
        <Text style={styles.note}>
          {sectorName ? "Nenhuma opção disponível" : "Escolha o setor primeiro"}
        </Text>
      ) : (
        <View style={styles.field}>
          <Text style={styles.label}>
            {`Cargos do setor ${sectorName} na propriedade ${propertyName}`}
          </Text>
          <View accessibilityRole="radiogroup" style={styles.options}>
            {options.map((option, index) => {
              const checked = option.value === selected;

              return (
                <Pressable
                  accessibilityLabel={option.label}
                  accessibilityRole="radio"
                  accessibilityState={{ checked }}
                  key={option.value}
                  onPress={() => setDraft(option.value)}
                  style={({ pressed }) => [
                    styles.option,
                    index > 0 && styles.optionDivider,
                    pressed && styles.pressed,
                  ]}
                >
                  <Text style={[styles.optionText, checked && styles.optionTextChecked]}>
                    {option.label}
                  </Text>
                  <View style={[styles.radio, checked && styles.radioChecked]}>
                    {checked ? <View style={styles.radioDot} /> : null}
                  </View>
                </Pressable>
              );
            })}
          </View>
          <Text style={styles.note}>Só aparecem cargos ativos do setor escolhido.</Text>
        </View>
      )}
    </BottomSheet>
  );
}

const styles = StyleSheet.create({
  field: { gap: 6 },
  label: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    textTransform: "uppercase",
    color: colors.palette.grey[600],
  },
  options: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  option: {
    minHeight: 48,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  optionDivider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  optionText: {
    ...fontVariants.inter.regular,
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  optionTextChecked: { ...fontVariants.inter.semiBold },
  radio: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 2,
    borderColor: colors.palette.grey[400],
    borderRadius: 11,
  },
  radioChecked: { borderColor: colors.brand.primary },
  radioDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.brand.primary,
  },
  note: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  confirm: { borderRadius: 12 },
  confirmText: { ...fontVariants.inter.semiBold, lineHeight: 20 },
  confirmDisabled: {
    opacity: 1,
    backgroundColor: colors.palette.grey[200],
    borderColor: colors.palette.grey[200],
  },
  confirmDisabledText: { color: colors.palette.grey[400] },
  pressed: { opacity: 0.72 },
});
