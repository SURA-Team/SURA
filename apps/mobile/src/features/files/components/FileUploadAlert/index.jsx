import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

export const UPLOAD_ALERT_TONES = Object.freeze({
  DANGER: "danger",
  WARNING: "warning",
  INFO: "info",
});

const TONES = {
  // Recusa e falha (ARQ 01.08, 01.09, 01.11 e 01.15).
  [UPLOAD_ALERT_TONES.DANGER]: {
    icon: "alert-circle",
    background: colors.wireframe.dangerNoticeSurface,
    color: colors.wireframe.dangerNoticeText,
  },
  // Parte dos arquivos fica de fora ou não foi enviada (ARQ 01.12, 01.16 e 01.34).
  [UPLOAD_ALERT_TONES.WARNING]: {
    icon: "alert-triangle",
    background: colors.wireframe.warningNoticeSurface,
    color: colors.wireframe.warningNoticeText,
  },
  // Informação da revisão de vários arquivos (ARQ 01.06).
  [UPLOAD_ALERT_TONES.INFO]: {
    icon: "info",
    background: colors.palette.primary[50],
    color: colors.brand.deep,
  },
};

/**
 * Aviso do envio de arquivo, com título opcional e a mensagem, nos tons dos
 * frames ARQ 01. Recusa, falha e aviso são anunciados pelo leitor de tela.
 *
 * @param {"danger" | "warning" | "info"} [tone] `UPLOAD_ALERT_TONES`.
 * @param {object} [descriptionStyle] ajuste da mensagem, como a letra média do ARQ 02.28.
 */
export default function FileUploadAlert({
  tone = UPLOAD_ALERT_TONES.DANGER,
  title,
  description,
  descriptionStyle,
  style,
}) {
  const config = TONES[tone] ?? TONES[UPLOAD_ALERT_TONES.DANGER];
  const announces = tone !== UPLOAD_ALERT_TONES.INFO;

  return (
    <View
      accessibilityLiveRegion={announces ? "polite" : undefined}
      accessibilityRole={announces ? "alert" : undefined}
      style={[styles.alert, { backgroundColor: config.background }, style]}
    >
      <Icon color={config.color} name={config.icon} size={20} />
      <View style={styles.texts}>
        {title ? <Text style={[styles.title, { color: config.color }]}>{title}</Text> : null}
        {description ? (
          <Text style={[styles.description, { color: config.color }, descriptionStyle]}>
            {description}
          </Text>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  alert: {
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
  },
  texts: { flex: 1, gap: 4 },
  title: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  description: { ...fontVariants.inter.regular, fontSize: 13, lineHeight: 19 },
});
