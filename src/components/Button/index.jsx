import { Pressable, StyleSheet, Text } from "react-native";
import Icon from "../Icon";
import Loading from "../Loading";

export const BUTTON_SIZES = Object.freeze({
  GIANT: "giant",
  LARGE: "large",
  MEDIUM: "medium",
  SMALL: "small",
  TINY: "tiny",
});

export const BUTTON_CONTENTS = Object.freeze({
  ICON_TEXT: "icon-text",
  ICON_ONLY: "icon-only",
});

export const BUTTON_STYLES = Object.freeze({
  PRIMARY: "primary",
  SECONDARY: "secondary",
  OUTLINE: "outline",
  CLEAR: "clear",
});

export default function Button({
  label,
  onPress,
  size = BUTTON_SIZES.MEDIUM,
  content = BUTTON_CONTENTS.ICON_TEXT,
  buttonStyle = BUTTON_STYLES.PRIMARY,
  iconLeft,
  iconRight,
  iconColor,
  iconSize,
  disabled = false,
  loading = false,
  style,
  textStyle,
  accessibilityLabel,
  ...pressableProps
}) {
  const normalizedSize = String(size).toLowerCase();
  const normalizedContent = String(content).trim().toLowerCase();
  const normalizedButtonStyle = String(buttonStyle).toLowerCase();
  const sizeConfig = sizeConfigs[normalizedSize] ?? sizeConfigs.medium;
  const buttonStyleConfig =
    buttonStyleConfigs[normalizedButtonStyle] ?? buttonStyleConfigs.primary;
  const isIconOnly = [
    BUTTON_CONTENTS.ICON_ONLY,
    "only-icon",
    "only-icons",
    "icons-only",
    "only icons",
  ].includes(normalizedContent);
  const iconOnlyName = iconLeft ?? iconRight;
  const resolvedIconColor = iconColor ?? buttonStyleConfig.iconColor;
  const resolvedIconSize = iconSize ?? sizeConfig.iconSize;
  const isDisabled = disabled || loading;

  return (
    <Pressable
      style={({ pressed }) => [
        styles.button,
        sizeConfig.button,
        buttonStyleConfig.button,
        isIconOnly && sizeConfig.iconOnly,
        pressed && !isDisabled && styles.pressed,
        disabled && !loading && styles.disabled,
        style,
      ]}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? label}
      accessibilityState={{ disabled: isDisabled, busy: loading }}
      disabled={isDisabled}
      onPress={onPress}
      {...pressableProps}
    >
      {loading ? (
        <Loading
          accessible={false}
          color={resolvedIconColor}
          size={resolvedIconSize}
        />
      ) : isIconOnly ? (
        iconOnlyName && (
          <Icon
            name={iconOnlyName}
            size={resolvedIconSize}
            color={resolvedIconColor}
          />
        )
      ) : (
        <>
          {iconLeft && (
            <Icon
              name={iconLeft}
              size={resolvedIconSize}
              color={resolvedIconColor}
            />
          )}

          {label && (
            <Text
              numberOfLines={1}
              style={[
                styles.text,
                sizeConfig.text,
                buttonStyleConfig.text,
                textStyle,
              ]}
            >
              {label}
            </Text>
          )}

          {iconRight && (
            <Icon
              name={iconRight}
              size={resolvedIconSize}
              color={resolvedIconColor}
            />
          )}
        </>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    alignSelf: "stretch",
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    borderWidth: 1,
  },
  pressed: {
    opacity: 0.8,
    transform: [{ scale: 0.98 }],
  },
  disabled: {
    opacity: 0.45,
  },
  text: {
    fontFamily: "Montserrat_600SemiBold",
    textAlign: "center",
  },
  giantButton: {
    height: 56,
    borderRadius: 16,
    paddingHorizontal: 24,
  },
  giantIconOnly: {
    alignSelf: "flex-start",
    width: 56,
    paddingHorizontal: 0,
  },
  giantText: {
    fontSize: 16,
  },
  largeButton: {
    height: 48,
    borderRadius: 14,
    paddingHorizontal: 20,
  },
  largeIconOnly: {
    alignSelf: "flex-start",
    width: 48,
    paddingHorizontal: 0,
  },
  largeText: {
    fontSize: 16,
  },
  mediumButton: {
    height: 40,
    borderRadius: 12,
    paddingHorizontal: 16,
  },
  mediumIconOnly: {
    alignSelf: "flex-start",
    width: 40,
    paddingHorizontal: 0,
  },
  mediumText: {
    fontSize: 14,
  },
  smallButton: {
    height: 32,
    borderRadius: 10,
    paddingHorizontal: 14,
  },
  smallIconOnly: {
    alignSelf: "flex-start",
    width: 32,
    paddingHorizontal: 0,
  },
  smallText: {
    fontSize: 12,
  },
  tinyButton: {
    height: 24,
    borderRadius: 8,
    paddingHorizontal: 10,
  },
  tinyIconOnly: {
    alignSelf: "flex-start",
    width: 24,
    paddingHorizontal: 0,
  },
  tinyText: {
    fontSize: 10,
  },
  primaryButton: {
    backgroundColor: "#4A45C0",
    borderColor: "#4A45C0",
  },
  primaryText: {
    color: "#FFFFFF",
  },
  secondaryButton: {
    backgroundColor: "#FFFFFF",
    borderColor: "#FFFFFF",
  },
  secondaryText: {
    color: "#382BB7",
  },
  outlineButton: {
    backgroundColor: "transparent",
    borderColor: "#4A45C0",
  },
  outlineText: {
    color: "#4A45C0",
  },
  clearButton: {
    backgroundColor: "transparent",
    borderColor: "transparent",
  },
  clearText: {
    color: "#4A45C0",
  },
});

const sizeConfigs = {
  giant: {
    button: styles.giantButton,
    iconOnly: styles.giantIconOnly,
    text: styles.giantText,
    iconSize: 24,
  },
  large: {
    button: styles.largeButton,
    iconOnly: styles.largeIconOnly,
    text: styles.largeText,
    iconSize: 22,
  },
  medium: {
    button: styles.mediumButton,
    iconOnly: styles.mediumIconOnly,
    text: styles.mediumText,
    iconSize: 20,
  },
  small: {
    button: styles.smallButton,
    iconOnly: styles.smallIconOnly,
    text: styles.smallText,
    iconSize: 16,
  },
  tiny: {
    button: styles.tinyButton,
    iconOnly: styles.tinyIconOnly,
    text: styles.tinyText,
    iconSize: 12,
  },
};

const buttonStyleConfigs = {
  primary: {
    button: styles.primaryButton,
    text: styles.primaryText,
    iconColor: "#FFFFFF",
  },
  secondary: {
    button: styles.secondaryButton,
    text: styles.secondaryText,
    iconColor: "#382BB7",
  },
  outline: {
    button: styles.outlineButton,
    text: styles.outlineText,
    iconColor: "#4A45C0",
  },
  clear: {
    button: styles.clearButton,
    text: styles.clearText,
    iconColor: "#4A45C0",
  },
};
