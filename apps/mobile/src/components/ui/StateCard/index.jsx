import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

export const STATE_CARD_TONES = Object.freeze({
  BRAND: "brand",
  // Disco cinza: sem resultados e não encontrado nos frames de cargo (CARG
  // 07.09 e 07.32), nos estados de busca e de acesso (PROP 09.10, 09.11 e 09.48) e nas
  // telas de pasta (ARQ 02.03, 02.05, 02.07, 02.35 e 02.41).
  NEUTRAL: "neutral",
  WARNING: "warning",
  // Vazio de Minhas tarefas (TAR 36.06 e 36.07): disco cinza com ícone grey 500.
  TASK_NEUTRAL: "taskNeutral",
  // Erro de Minhas tarefas (TAR 36.08).
  ATTENTION: "attention",
});

export const STATE_CARD_APPEARANCES = Object.freeze({
  DEFAULT: "default",
  // Cartões de estado dos frames de cargo (CARG 07.08 a 07.12, 07.32 e 07.33):
  // ícone de 32, disco âmbar no aviso e botão de contorno de raio 12 sobre o
  // fundo da tela (SPEC-007, D18).
  FRAME: "frame",
});

const TONES = {
  [STATE_CARD_TONES.BRAND]: {
    circle: colors.palette.primary[50],
    icon: colors.brand.primary,
  },
  [STATE_CARD_TONES.NEUTRAL]: {
    circle: colors.palette.grey[100],
    icon: colors.palette.grey[600],
  },
  [STATE_CARD_TONES.WARNING]: {
    circle: colors.palette.yellow[50],
    icon: colors.palette.yellow[800],
  },
  [STATE_CARD_TONES.TASK_NEUTRAL]: {
    circle: colors.palette.grey[100],
    icon: colors.palette.grey[500],
  },
  [STATE_CARD_TONES.ATTENTION]: {
    circle: colors.tasks.returnedBackground,
    icon: colors.tasks.attentionIcon,
  },
};

// Nos dois modos de frame, o ícone do disco cinza é grey 500.
const PROPERTY_FRAME_TONES = {
  ...TONES,
  [STATE_CARD_TONES.NEUTRAL]: {
    circle: colors.palette.grey[100],
    icon: colors.palette.grey[500],
  },
};

const FRAME_TONES = {
  ...PROPERTY_FRAME_TONES,
  [STATE_CARD_TONES.WARNING]: {
    circle: colors.frames.warningSurface,
    icon: colors.frames.warningIcon,
  },
};

/**
 * Estado de uma lista que não tem itens para mostrar: vazio, nenhum resultado,
 * erro de carregamento ou sem permissão (PROP 01.2, 01.3, 01.4 e 01.6, e os
 * mesmos estados de setores e cargos).
 *
 * @param {string} icon nome do `Icon`.
 * @param {"brand" | "warning" | "neutral" | "taskNeutral" | "attention"} [tone]
 *   `STATE_CARD_TONES`.
 * @param {number} [iconSize] tamanho do ícone dentro do círculo; sem ele, 28, ou 32
 *   nos frames.
 * @param {string} [iconColor] cor do ícone, para o frame que a desenha diferente da
 *   do tom, como o cadeado preto do TAR 38.06.
 * @param {{ label: string, onPress: () => void }} [secondaryAction] segundo botão,
 *   de contorno, abaixo do primeiro; com ele, os dois ocupam a largura do cartão
 *   (ARQ 02.03, 02.35 e 02.41).
 * @param {{ label: string, onPress: () => void, primary?: boolean, disabled?: boolean,
 *   style?: object, textStyle?: object }} [action] botão único do cartão; contorno
 *   por padrão, preenchido com `primary`.
 * @param {object} [titleStyle] letra do título, para o frame que a desenha diferente,
 *   como o NOTIF 40.10.
 * @param {"default" | "frame"} [appearance] `STATE_CARD_APPEARANCES`, para os
 *   frames de cargo.
 * @param {"default" | "frame"} [variant] `frame` segue o "Estado" das páginas
 *   SPEC 009 e SPEC 013 do Figma (PROP 09.10 e 09.48): 32 em cima e embaixo,
 *   ícone de 32, título e frase com altura de linha 145% e botão com texto
 *   em 16 e borda de 1,5.
 */
export default function StateCard({
  icon,
  iconSize,
  iconColor,
  tone = STATE_CARD_TONES.BRAND,
  title,
  description,
  action,
  secondaryAction,
  appearance = STATE_CARD_APPEARANCES.DEFAULT,
  variant = "default",
  style,
  titleStyle,
}) {
  const isJobTitleFrame = appearance === STATE_CARD_APPEARANCES.FRAME;
  const isPropertyFrame = !isJobTitleFrame && variant === "frame";
  const isFrame = isJobTitleFrame || isPropertyFrame;
  const tones = isJobTitleFrame ? FRAME_TONES : isPropertyFrame ? PROPERTY_FRAME_TONES : TONES;
  const config = tones[tone] ?? tones[STATE_CARD_TONES.BRAND];
  const frameStyles = isJobTitleFrame ? jobTitleFrameStyles : propertyFrameStyles;

  return (
    <View accessibilityLiveRegion="polite" style={[styles.card, isFrame && frameStyles.card, style]}>
      <View style={[styles.circle, { backgroundColor: config.circle }]}>
        <Icon color={iconColor ?? config.icon} name={icon} size={iconSize ?? (isFrame ? 32 : 28)} />
      </View>
      <Text accessibilityRole="header" style={[styles.title, isFrame && frameStyles.title, titleStyle]}>
        {title}
      </Text>
      {description ? (
        <Text style={[styles.description, isFrame && frameStyles.description]}>{description}</Text>
      ) : null}
      {action ? (
        <Button
          buttonStyle={action.primary ? BUTTON_STYLES.PRIMARY : BUTTON_STYLES.OUTLINE}
          disabled={action.disabled}
          label={action.label}
          onPress={action.onPress}
          size={BUTTON_SIZES.LARGE}
          style={[
            styles.action,
            secondaryAction && styles.actionWide,
            !action.primary && styles.actionOutline,
            isFrame && frameStyles.action,
            isFrame && !action.primary && frameStyles.actionOutline,
            action.style,
          ]}
          textStyle={[styles.actionText, isFrame && frameStyles.actionText, action.textStyle]}
        />
      ) : null}
      {secondaryAction ? (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label={secondaryAction.label}
          onPress={secondaryAction.onPress}
          size={BUTTON_SIZES.LARGE}
          style={[
            styles.action,
            action && styles.actionWide,
            styles.actionOutline,
            isFrame && frameStyles.action,
            isFrame && frameStyles.actionOutline,
          ]}
          textStyle={[styles.actionText, isFrame && frameStyles.actionText]}
        />
      ) : null}
    </View>
  );
}

// `variant="frame"`: valores do PROP 09.10 ("Estado — Setor ou propriedade não encontrados").
const propertyFrameStyles = StyleSheet.create({
  card: { paddingVertical: 32 },
  title: { lineHeight: 26 },
  description: { lineHeight: 20 },
  action: { paddingHorizontal: 20, borderRadius: 12 },
  actionOutline: { borderWidth: 1.5 },
  actionText: { fontSize: 16, lineHeight: 20 },
});

const styles = StyleSheet.create({
  card: {
    paddingVertical: 40,
    paddingHorizontal: 24,
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  circle: {
    width: 64,
    height: 64,
    borderRadius: 32,
    alignItems: "center",
    justifyContent: "center",
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 18,
    lineHeight: 22,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 18,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  action: { alignSelf: "center", paddingHorizontal: 24, borderRadius: 10 },
  actionWide: { alignSelf: "stretch" },
  actionOutline: { backgroundColor: colors.surface.default },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
});

// `STATE_CARD_APPEARANCES.FRAME` (CARG 07.08 a 07.12, 07.32 e 07.33).
const jobTitleFrameStyles = StyleSheet.create({
  card: { paddingVertical: 32 },
  title: { lineHeight: 26 },
  description: { lineHeight: 20 },
  // Botão do tamanho do texto: 20 + 8 de cada lado, raio 12.
  action: { paddingHorizontal: 28, borderRadius: 12 },
  actionOutline: { borderWidth: 2, backgroundColor: "transparent" },
  actionText: { fontSize: 16, lineHeight: 20 },
});
