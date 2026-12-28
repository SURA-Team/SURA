import { Pressable, StyleSheet, Text } from "react-native";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import { colors, fontVariants, typography } from "@/theme";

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
  // Ações destrutivas, como inativar: o vermelho avisa antes do toque.
  DANGER: "danger",
});

// Aparência do botão desabilitado: `FADED` (padrão) esmaece a cor do botão;
// `NEUTRAL` troca por fundo e texto cinza, como nos frames de cargo (CARG 07.13
// e 07.26). Com `NEUTRAL`, o envio com `loadingLabel` também fica cinza e só
// com o texto, sem o indicador girando ("Enviando…", CARG 07.20).
export const BUTTON_DISABLED_APPEARANCES = Object.freeze({
  FADED: "faded",
  NEUTRAL: "neutral",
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
  disabledAppearance = BUTTON_DISABLED_APPEARANCES.FADED,
  loading = false,
  // Texto ao lado do indicador enquanto `loading`, como "Enviando…" (PROP 02.6).
  loadingLabel,
  style,
  textStyle,
  // Encolhe o rótulo até 85% para caber numa linha, em vez de cortá-lo com
  // reticências, em telas estreitas ou com a fonte do sistema maior.
  shrinkLabel = false,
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
  const isNeutralLoading =
    loading && Boolean(loadingLabel) && disabledAppearance === BUTTON_DISABLED_APPEARANCES.NEUTRAL;
  const isNeutralDisabled =
    (disabled && !loading && disabledAppearance === BUTTON_DISABLED_APPEARANCES.NEUTRAL) ||
    isNeutralLoading;
  const resolvedIconColor = isNeutralDisabled
    ? colors.palette.grey[400]
    : (iconColor ?? buttonStyleConfig.iconColor);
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
        disabled && !loading && (isNeutralDisabled ? styles.disabledNeutral : styles.disabled),
        isNeutralLoading && styles.disabledNeutral,
        loading && loadingLabel && !isNeutralLoading && styles.loadingWithLabel,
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
        <>
          {isNeutralLoading ? null : (
            <Loading
              accessible={false}
              color={resolvedIconColor}
              size={loadingLabel ? 18 : resolvedIconSize}
            />
          )}
          {loadingLabel ? (
            <Text
              numberOfLines={1}
              style={[
                styles.text,
                sizeConfig.text,
                buttonStyleConfig.text,
                textStyle,
                isNeutralLoading && styles.disabledNeutralText,
              ]}
            >
              {loadingLabel}
            </Text>
          ) : null}
        </>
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
              adjustsFontSizeToFit={shrinkLabel}
              minimumFontScale={shrinkLabel ? 0.85 : undefined}
              numberOfLines={1}
              style={[
                styles.text,
                sizeConfig.text,
                buttonStyleConfig.text,
                textStyle,
                isNeutralDisabled && styles.disabledNeutralText,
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
  disabledNeutral: {
    backgroundColor: colors.palette.grey[200],
    borderColor: colors.palette.grey[200],
  },
  disabledNeutralText: { color: colors.palette.grey[400] },
  loadingWithLabel: {
    gap: 4,
    opacity: 0.85,
  },
  text: {
    ...fontVariants.inter.semiBold,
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
    ...typography.h6,
  },
  // Botão de 48 dos frames: raio 12 e texto 16/20 (TAR 36.17 e CHAT 22.17).
  largeButton: {
    height: 48,
    borderRadius: 12,
    paddingHorizontal: 20,
  },
  largeIconOnly: {
    alignSelf: "flex-start",
    width: 48,
    paddingHorizontal: 0,
  },
  largeText: {
    ...typography.h6,
    lineHeight: 20,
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
    ...typography.p,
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
    ...typography.small,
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
    borderWidth: 1.5,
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
  dangerButton: {
    backgroundColor: colors.palette.red[700],
    borderColor: colors.palette.red[700],
  },
  dangerText: {
    color: colors.text.onBrand,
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
  danger: {
    button: styles.dangerButton,
    text: styles.dangerText,
    iconColor: colors.text.onBrand,
  },
};
