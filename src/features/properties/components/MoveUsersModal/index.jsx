import { useRef, useState } from "react";
import { Modal, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import SelectField from "@/components/ui/SelectField";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Escolha da propriedade que vai receber os usuários selecionados.
 *
 * @param {{ label: string, value: string }[] | null} options destinos possíveis.
 *   `null` enquanto carregam.
 * @param {(targetPropertyId: string) => Promise<void>} onConfirm faz a mudança.
 *   Se rejeitar, o modal continua aberto com a mensagem de `getErrorMessage`.
 */
export default function MoveUsersModal({
  visible,
  selectedCount,
  options,
  onConfirm,
  getErrorMessage,
  onRequestClose,
}) {
  const [targetId, setTargetId] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  // O estado só troca o cartão pelo loading na próxima renderização; um toque
  // duplo antes disso moveria os colaboradores duas vezes.
  const isSubmittingRef = useRef(false);
  const [errorMessage, setErrorMessage] = useState("");

  function reset() {
    setTargetId(null);
    setErrorMessage("");
  }

  function handleClose() {
    if (isSubmitting) return;

    reset();
    onRequestClose?.();
  }

  async function handleConfirm() {
    if (!targetId || isSubmittingRef.current) return;

    isSubmittingRef.current = true;
    setIsSubmitting(true);
    setErrorMessage("");

    try {
      await onConfirm?.(targetId);
      reset();
    } catch (error) {
      setErrorMessage(getErrorMessage?.(error) ?? error?.message ?? "");
    } finally {
      isSubmittingRef.current = false;
      setIsSubmitting(false);
    }
  }

  const isLoadingOptions = options === null;
  const hasOptions = Boolean(options?.length);

  return (
    <Modal
      animationType="fade"
      onRequestClose={handleClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <View style={[styles.overlay, isSubmitting && styles.loadingOverlay]}>
        {/* Durante a mudança o cartão sai de cena, como no `AppModal`: trocar o
            destino ali não mudaria o que já foi enviado. */}
        {isSubmitting ? (
          <Loading accessibilityLabel="Movendo colaboradores" />
        ) : (
          <View accessibilityViewIsModal style={styles.card}>
            <Text accessibilityRole="header" style={styles.title}>
              Mover para outra propriedade
            </Text>
            <Text style={styles.description}>
              {selectedCount === 1
                ? "O colaborador selecionado deixa esta propriedade e passa a constar na escolhida."
                : `Os ${selectedCount} colaboradores selecionados deixam esta propriedade e passam a constar na escolhida.`}
            </Text>

            {hasOptions || isLoadingOptions ? (
              <SelectField
                label="Propriedade de destino"
                onChange={(value) => {
                  setTargetId(value);
                  setErrorMessage("");
                }}
                options={options ?? []}
                placeholder={
                  isLoadingOptions ? "Carregando propriedades…" : "Selecione"
                }
                value={targetId}
              />
            ) : (
              <Text style={styles.description}>
                Não há outra propriedade ativa para receber esses colaboradores.
              </Text>
            )}

            {errorMessage ? (
              <Text accessibilityRole="alert" style={styles.errorText}>
                {errorMessage}
              </Text>
            ) : null}

            <View style={styles.actions}>
              <Button
                disabled={!targetId}
                label="Mover colaboradores"
                onPress={handleConfirm}
                size={BUTTON_SIZES.LARGE}
              />
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label="Cancelar"
                onPress={handleClose}
                size={BUTTON_SIZES.LARGE}
              />
            </View>
          </View>
        )}
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
    backgroundColor: colors.overlay.modal,
  },
  loadingOverlay: { backgroundColor: colors.overlay.loading },
  card: {
    width: "100%",
    maxWidth: 380,
    padding: 24,
    gap: 14,
    borderRadius: 28,
    backgroundColor: colors.surface.modal,
  },
  title: {
    ...typography.h4,
    ...fontVariants.montserrat.bold,
    color: colors.text.black,
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondaryAlt,
  },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
  },
  actions: { marginTop: 4, gap: 10 },
});
