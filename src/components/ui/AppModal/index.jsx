import { useState } from "react";
import { Keyboard, Modal, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import { colors, fontVariants, radii, spacing, typography } from "@/theme";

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

  async function handleAction(action, actionKey) {
    const result = action?.onPress?.();

    if (result && typeof result.then === "function") {
      setLoadingAction(actionKey);
      try {
        await result;
      } finally {
        setLoadingAction(null);
      }
    }

    if (action?.closeOnPress !== false) {
      onRequestClose?.();
    }
  }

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
    padding: spacing.xxl,
    backgroundColor: colors.overlay.modal,
  },
  loadingOverlay: {
    backgroundColor: colors.overlay.loading,
  },
  card: {
    width: "100%",
    maxWidth: 360,
    borderRadius: radii.r28,
    padding: spacing.xxl,
    backgroundColor: colors.surface.modal,
  },
  iconContainer: {
    width: "100%",
    alignItems: "center",
    justifyContent: "center",
    marginBottom: spacing.lg
  },
  title: {
    ...typography.h3,
    ...fontVariants.montserrat.bold,
    color: colors.text.black,
    textAlign: "center",
    marginBottom: spacing.sm
  },
  description: {
    ...typography.body,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondaryAlt,
    textAlign: "center",
    marginBottom: spacing.lg
  },
  actions: {
    gap: spacing.smd,
  },
});
