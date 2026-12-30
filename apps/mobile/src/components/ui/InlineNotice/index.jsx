import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

export const NOTICE_TONES = Object.freeze({
  ERROR: "error",
  SUCCESS: "success",
});

export const NOTICE_APPEARANCES = Object.freeze({
  DEFAULT: "default",
  // Aviso de erro dos frames de cargo (CARG 07.11, 07.19 e 07.22): fundo
  // rosado sem borda, ícone de 20 e texto de 13 em #B3261E (SPEC-007, D18).
  // Com título, os espaços são os do PROP 05.45.
  FRAME: "frame",
});

const TONES = {
  [NOTICE_TONES.ERROR]: {
    icon: "alert-circle",
    iconSize: 18,
    iconColor: colors.wireframe.errorStrong,
    container: {
      backgroundColor: colors.wireframe.errorSurface,
      borderColor: colors.wireframe.errorBorder,
      padding: 12,
    },
    textColor: colors.wireframe.errorText,
  },
  [NOTICE_TONES.SUCCESS]: {
    icon: "check",
    iconSize: 20,
    iconColor: colors.palette.green[800],
    container: {
      backgroundColor: colors.palette.green[50],
      borderColor: colors.wireframe.successBorder,
      padding: 14,
    },
    textColor: colors.palette.green[800],
  },
};

const FRAME_ERROR = {
  icon: "alert-circle",
  iconSize: 20,
  iconColor: colors.frames.error,
  container: {
    backgroundColor: colors.frames.errorSurface,
    borderWidth: 0,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  textColor: colors.frames.error,
  textsStyle: { gap: 4 },
  titleStyle: { lineHeight: 20 },
  messageStyle: { lineHeight: 19 },
};

/**
 * Aviso no fluxo da tela, sem sobrepor nada: o "Corrija os campos destacados"
 * do formulário (PROP 02.5) e o "Alterações salvas" da edição (PROP 04.5).
 *
 * @param {"error" | "success"} [tone] `NOTICE_TONES`.
 * @param {string} [title] linha em destaque, acima da mensagem.
 * @param {"default" | "frame"} [appearance] `NOTICE_APPEARANCES`; o "frame"
 *   vale para o tom de erro.
 */
export default function InlineNotice({
  tone = NOTICE_TONES.ERROR,
  title,
  message,
  appearance = NOTICE_APPEARANCES.DEFAULT,
  style,
}) {
  const config =
    appearance === NOTICE_APPEARANCES.FRAME && tone === NOTICE_TONES.ERROR
      ? FRAME_ERROR
      : (TONES[tone] ?? TONES[NOTICE_TONES.ERROR]);

  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole={tone === NOTICE_TONES.ERROR ? "alert" : undefined}
      style={[styles.container, config.container, style]}
    >
      <Icon color={config.iconColor} name={config.icon} size={config.iconSize} />
      <View style={[styles.texts, config.textsStyle]}>
        {title ? (
          <Text style={[styles.title, config.titleStyle, { color: config.textColor }]}>
            {title}
          </Text>
        ) : null}
        <Text
          style={[
            title ? styles.message : styles.messageOnly,
            config.messageStyle,
            { color: config.textColor },
          ]}
        >
          {message}
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    borderWidth: 1,
    borderRadius: 12,
  },
  texts: { flex: 1, gap: 2 },
  title: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 18 },
  message: { ...fontVariants.inter.regular, fontSize: 13, lineHeight: 16 },
  messageOnly: { ...fontVariants.inter.medium, fontSize: 13, lineHeight: 18 },
});
