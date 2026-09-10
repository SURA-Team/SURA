import { Pressable, StyleSheet, Text } from "react-native";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import { colors, fontVariants, radii, spacing, typography } from "@/theme";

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
    gap: spacing.sm,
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
    ...fontVariants.montserrat.semiBold,
    textAlign: "center",
  },
  giantButton: {
    height: 56,
    borderRadius: radii.r16,
    paddingHorizontal: spacing.xxl,
  },
  giantIconOnly: {
    alignSelf: "flex-start",
    width: 56,
    paddingHorizontal: 0,
  },
  giantText: {
    ...typography.h6,
  },
  largeButton: {
    height: 48,
    borderRadius: radii.r14,
    paddingHorizontal: spacing.xl,
  },
  largeIconOnly: {
    alignSelf: "flex-start",
    width: 48,
    paddingHorizontal: 0,
  },
  largeText: {
    ...typography.h6,
  },
  mediumButton: {
    height: 40,
    borderRadius: radii.r12,
    paddingHorizontal: spacing.lg,
  },
  mediumIconOnly: {
    alignSelf: "flex-start",
    width: 40,
    paddingHorizontal: 0,
  },
  mediumText: {
    ...typography.p,
  },
  smallButton: {
    height: 32,
    borderRadius: radii.r10,
    paddingHorizontal: 14,
  },
  smallIconOnly: {
    alignSelf: "flex-start",
    width: 32,
    paddingHorizontal: 0,
  },
  smallText: {
    ...typography.small,
  },
  tinyButton: {
    height: 24,
    borderRadius: radii.r8,
    paddingHorizontal: spacing.smd,
  },
  tinyIconOnly: {
    alignSelf: "flex-start",
    width: 24,
    paddingHorizontal: 0,
  },
  tinyText: {
    ...typography.small,
  },
  primaryButton: {
    backgroundColor: colors.brand.primary,
    borderColor: colors.brand.primary,
  },
  primaryText: {
    color: colors.text.onBrand,
  },
  secondaryButton: {
    backgroundColor: colors.surface.default,
    borderColor: colors.surface.default,
  },
  secondaryText: {
    color: colors.brand.primaryDark,
  },
  outlineButton: {
    backgroundColor: "transparent",
    borderColor: colors.brand.primary,
  },
  outlineText: {
    color: colors.brand.primary,
  },
  clearButton: {
    backgroundColor: "transparent",
    borderColor: "transparent",
  },
  clearText: {
    color: colors.brand.primary,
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
    iconColor: colors.text.onBrand,
  },
  secondary: {
    button: styles.secondaryButton,
    text: styles.secondaryText,
    iconColor: colors.brand.primaryDark,
  },
  outline: {
    button: styles.outlineButton,
    text: styles.outlineText,
    iconColor: colors.brand.primary,
  },
  clear: {
    button: styles.clearButton,
    text: styles.clearText,
    iconColor: colors.brand.primary,
  },
};
