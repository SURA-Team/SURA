import { useEffect, useRef, useState } from "react";
import { Keyboard, Modal, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import { colors, fontVariants, typography } from "@/theme";

export default function AppModal({
  visible,
  iconName,
  iconSize = 64,
  iconColor,
  title,
  description,
  primaryAction,
  secondaryAction,
  onRequestClose,
}) {
  const [loadingAction, setLoadingAction] = useState(null);
  // Uma ação por vez. O loading só aparece na próxima renderização, e o cartão
  // continua tocável durante a animação de saída: sem a trava, um toque duplo
  // repetiria a ação — inativaria de novo, ou voltaria duas telas.
  const isHandlingRef = useRef(false);

  async function handleAction(action, actionKey) {
    if (isHandlingRef.current) return;
    isHandlingRef.current = true;

    const closesOnPress = action?.closeOnPress !== false;

    try {
      const result = action?.onPress?.();

      if (result && typeof result.then === "function") {
        setLoadingAction(actionKey);
        try {
          await result;
        } finally {
          setLoadingAction(null);
        }
      }

      if (closesOnPress) onRequestClose?.();
    } catch (error) {
      // O modal continua aberto: precisa aceitar uma nova tentativa.
      isHandlingRef.current = false;
      throw error;
    }

    // Quando fecha, a trava só sai na próxima abertura.
    if (!closesOnPress) isHandlingRef.current = false;
  }

  useEffect(() => {
    if (visible) isHandlingRef.current = false;
  }, [visible]);

  return (
    <Modal
      visible={visible}
      transparent
      animationType="fade"
      statusBarTranslucent
      onShow={() => Keyboard.dismiss()}
      onRequestClose={loadingAction ? () => {} : onRequestClose}
    >
      <View style={[styles.overlay, loadingAction && styles.loadingOverlay]}>
        {loadingAction ? (
          <Loading accessibilityLabel="Processando ação" />
        ) : (
          <View
            accessibilityRole="alert"
            accessibilityLabel={title}
            style={styles.card}
          >
            {iconName ? (
              <View style={styles.iconContainer}>
                <Icon name={iconName} size={iconSize} color={iconColor} />
              </View>
            ) : null}

            {title ? <Text style={styles.title}>{title}</Text> : null}
            {description ? (
              <Text style={styles.description}>{description}</Text>
            ) : null}

            <View style={styles.actions}>
              {primaryAction ? (
                <Button
                  label={primaryAction.label}
                  size={primaryAction.size ?? BUTTON_SIZES.LARGE}
                  buttonStyle={
                    primaryAction.buttonStyle ?? BUTTON_STYLES.PRIMARY
                  }
                  onPress={() => handleAction(primaryAction, "primary")}
                />
              ) : null}

              {secondaryAction ? (
                <Button
                  label={secondaryAction.label}
                  size={secondaryAction.size ?? BUTTON_SIZES.LARGE}
                  buttonStyle={
                    secondaryAction.buttonStyle ?? BUTTON_STYLES.OUTLINE
                  }
                  onPress={() => handleAction(secondaryAction, "secondary")}
                />
              ) : null}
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
  loadingOverlay: {
    backgroundColor: colors.overlay.loading,
  },
  card: {
    width: "100%",
    maxWidth: 360,
    borderRadius: 28,
    padding: 24,
    backgroundColor: colors.surface.modal,
  },
  iconContainer: {
    width: "100%",
    alignItems: "center",
    justifyContent: "center",
    marginBottom: 16
  },
  title: {
    ...typography.h3,
    ...fontVariants.montserrat.bold,
    color: colors.text.black,
    textAlign: "center",
    marginBottom: 8
  },
  description: {
    ...typography.body,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondaryAlt,
    textAlign: "center",
    marginBottom: 16
  },
  actions: {
    gap: 10,
  },
});
