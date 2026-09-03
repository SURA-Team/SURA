import { Keyboard, Modal, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "../Button";
import Icon from "../Icon";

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
  function handleAction(action) {
    action?.onPress?.();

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
      onRequestClose={onRequestClose}
    >
      <View style={styles.overlay}>
        <View
          accessibilityRole="alert"
          accessibilityLabel={title}
          style={styles.card}
        >
          {iconName ? (
            <View style={styles.iconContainer}>
              <Icon
                name={iconName}
                size={iconSize}
                color={iconColor}
              />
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
                onPress={() => handleAction(primaryAction)}
              />
            ) : null}

            {secondaryAction ? (
              <Button
                label={secondaryAction.label}
                size={secondaryAction.size ?? BUTTON_SIZES.LARGE}
                buttonStyle={
                  secondaryAction.buttonStyle ?? BUTTON_STYLES.OUTLINE
                }
                onPress={() => handleAction(secondaryAction)}
              />
            ) : null}
          </View>
        </View>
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
    backgroundColor: "rgba(14, 13, 32, 0.5)",
  },
  card: {
    width: "100%",
    maxWidth: 360,
    borderRadius: 28,
    padding: 24,
    backgroundColor: "#FEFCF5",
  },
  iconContainer: {
    width: "100%",
    alignItems: "center",
    justifyContent: "center",
    marginBottom: 16
  },
  title: {
    color: "#000",
    fontFamily: "Montserrat_700Bold",
    fontSize: 24,
    textAlign: "center",
    marginBottom: 8
  },
  description: {
    color: "#4F5261",
    fontFamily: "Montserrat_400Regular",
    fontSize: 14,
    lineHeight: 20,
    textAlign: "center",
    marginBottom: 16
  },
  actions: {
    gap: 10,
  },
});
