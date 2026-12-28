import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

export const ALERT_TONES = Object.freeze({
  INFO: "info",
  SUCCESS: "success",
  WARNING: "warning",
  DANGER: "danger",
});

/** Desenho do aviso com `action`: o do PROP 09.27 ou o dos frames de Usuários. */
export const ALERT_APPEARANCES = Object.freeze({
  DEFAULT: "default",
  USERS: "users",
});

const TONE_STYLES = {
  info: {
    background: colors.status.infoBackground,
    border: colors.status.infoBorder,
    icon: "alert-circle",
    iconColor: colors.brand.primary,
  },
  success: {
    background: colors.status.successBackground,
    border: colors.status.successText,
    icon: "check-circle",
    iconColor: colors.status.successText,
  },
  warning: {
    background: colors.status.warningBackground,
    border: colors.status.warningText,
    icon: "alert-circle",
    iconColor: colors.status.warningText,
  },
  danger: {
    background: colors.status.dangerBackground,
    border: colors.status.dangerBorder,
    icon: "alert-circle",
    iconColor: colors.status.danger,
  },
};

/**
 * Aviso dentro da tela: título curto e, se precisar, uma frase de apoio.
 *
 * O tom vem com ícone e borda, além da cor, para não depender só dela. Avisos
 * de sucesso e de erro são anunciados pelo leitor de tela assim que aparecem.
 *
 * @param {{ label: string, onPress: () => void }} [action] link abaixo da
 *   frase, como o "Tentar novamente" do PROP 09.27 e dos avisos de falha na
 *   gravação de Vínculos (VINC 08.21 e 08.22).
 * @param {string} [icon] troca o ícone do tom, para telas cujo frame usa outro.
 * @param {object} [titleStyle] acrescentado ao estilo do título.
 * @param {object} [descriptionStyle] acrescentado ao estilo da frase de apoio.
 * @param {"default" | "users"} [appearance] `ALERT_APPEARANCES`. Com `users` e
 *   `action`, o aviso segue os frames USR 15.14 e 15.34: o de erro fica sem
 *   borda, com o texto em vermelho.
 */
export default function InlineAlert({
  tone = ALERT_TONES.INFO,
  title,
  description,
  action,
  icon,
  titleStyle,
  descriptionStyle,
  appearance = ALERT_APPEARANCES.DEFAULT,
  style,
}) {
  const toneStyle = TONE_STYLES[tone] ?? TONE_STYLES.info;
  const announces = tone !== ALERT_TONES.INFO;
  const usersAction = Boolean(action) && appearance === ALERT_APPEARANCES.USERS;
  const isErrorWithAction = usersAction && tone === ALERT_TONES.DANGER;

  return (
    <View
      accessibilityLiveRegion={announces ? "polite" : undefined}
      accessibilityRole={announces ? "alert" : undefined}
      style={[
        styles.container,
        { backgroundColor: toneStyle.background, borderColor: toneStyle.border },
        usersAction && actionStyles.container,
        isErrorWithAction && actionStyles.errorContainer,
        style,
      ]}
    >
      <Icon
        color={isErrorWithAction ? colors.wireframe.alertErrorText : toneStyle.iconColor}
        name={icon ?? toneStyle.icon}
        size={20}
      />
      <View style={[styles.texts, usersAction && actionStyles.texts]}>
        {/* Sem título, o texto fica alinhado ao ícone, sem uma linha vazia. */}
        {title ? (
          <Text
            style={[
              styles.title,
              usersAction && (description ? actionStyles.title : actionStyles.titleOnly),
              isErrorWithAction && actionStyles.errorText,
              titleStyle,
            ]}
          >
            {title}
          </Text>
        ) : null}
        {description ? (
          <Text
            style={[
              styles.description,
              usersAction && actionStyles.description,
              isErrorWithAction && actionStyles.errorText,
              descriptionStyle,
            ]}
          >
            {description}
          </Text>
        ) : null}
        {action ? (
          <Pressable
            accessibilityRole="button"
            hitSlop={usersAction ? ACTION_HIT_SLOP : 10}
            onPress={action.onPress}
            style={({ pressed }) => [
              usersAction ? actionStyles.action : styles.action,
              pressed && actionStyles.pressed,
            ]}
          >
            <Text style={usersAction ? actionStyles.actionText : styles.actionText}>
              {action.label}
            </Text>
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}

// O link tem 19 de altura; a área de toque chega aos 44 do frame.
const ACTION_HIT_SLOP = { top: 13, bottom: 13, left: 8, right: 8 };

// Valores do USR 15.14 (só o título) e do USR 15.34 (título e descrição).
const actionStyles = StyleSheet.create({
  container: { paddingHorizontal: 14, borderRadius: 12 },
  errorContainer: { borderWidth: 0, backgroundColor: colors.wireframe.alertErrorSurface },
  texts: { gap: 4 },
  title: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  titleOnly: { ...fontVariants.inter.medium, fontSize: 13, lineHeight: 19 },
  description: { fontSize: 13, lineHeight: 19 },
  errorText: { color: colors.wireframe.alertErrorText },
  action: { alignSelf: "flex-start" },
  actionText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.72 },
});

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    padding: 12,
    borderWidth: 1,
    borderRadius: 8,
  },
  texts: { flex: 1, gap: 2 },
  title: {
    ...typography.p,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  description: {
    ...typography.small,
    ...fontVariants.inter.regular,
    fontSize: 13,
    color: colors.text.secondary,
  },
  action: { alignSelf: "flex-start", marginTop: 4 },
  actionText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
});
