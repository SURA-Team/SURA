import { useEffect, useRef, useState } from "react";
import { Keyboard, Modal, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Pop-up dos wireframes. `children` entra entre o texto e as ações, para um
 * campo que a confirmação precise (a reativação de propriedade pede o
 * responsável); com ele, o cartão fica numa rolagem que sobe acima do teclado.
 * Com `iconBackgroundColor`, o ícone fica num círculo dessa cor (ver abaixo), e
 * `titleStyle` ajusta o título quando o frame o desenha diferente (ARQ 01.17); com
 * `titleSingleLine`, o título fica numa linha e encolhe até 80% para caber em
 * telas mais estreitas que o frame. Uma ação com
 * `disabled` aparece desabilitada. `tertiaryAction` é um link
 * abaixo dos botões, como "Cadastrar outra propriedade" (PROP 02.8). Uma ação
 * com `loadingLabel` mostra o carregamento no próprio botão, com o cartão à
 * vista, como o "Inativando…" do PROP 05.22 e o "Reativando…" do PROP 13.21;
 * sem ele, o cartão dá lugar ao indicador de carregamento.
 *
 * @param {"default" | "frame"} [variant] `frame` segue os pop-ups das páginas
 *   SPEC 009 e SPEC 013 do Figma (PROP 09.21, 13.14, 13.17, 13.18 e 13.27):
 *   largura de 342, título em Inter 22, frase em cinza 600, 16 entre os
 *   blocos e botões contornados com borda de 1,5. O ícone num círculo de fundo
 *   é um Retoque à parte (DEC-078, q7).
 * @param {string} [iconBackgroundColor] opcional: desenha o ícone num círculo
 *   de 64 com esta cor de fundo ("Pop-Up / Ícone do estado", DEC-078 q7; CHAT
 *   31.08 e 31.09). Sem ela, o ícone fica sem círculo, como antes.
 */
export default function AppModal({
  visible,
  iconName,
  iconSize = 64,
  iconColor,
  iconBackgroundColor,
  title,
  titleStyle,
  titleSingleLine = false,
  description,
  primaryAction,
  secondaryAction,
  tertiaryAction,
  onRequestClose,
  variant = "default",
  children,
}) {
  const isFrame = variant === "frame";
  const [loadingAction, setLoadingAction] = useState(null);
  const loadingInButton = [primaryAction, secondaryAction, tertiaryAction].some(
    (action, index) =>
      action?.loadingLabel && loadingAction === ["primary", "secondary", "tertiary"][index],
  );
  const showsLoadingOverlay = Boolean(loadingAction) && !loadingInButton;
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

  const card = (
    <View
      accessibilityRole="alert"
      accessibilityLabel={title}
      style={[styles.card, isFrame && frameStyles.card]}
    >
      {iconName ? (
        <View style={styles.iconContainer}>
          {iconBackgroundColor ? (
            <View
              testID="app-modal-icon-circle"
              style={[styles.iconCircle, { backgroundColor: iconBackgroundColor }]}
            >
              <Icon name={iconName} size={iconSize} color={iconColor} />
            </View>
          ) : (
            <Icon name={iconName} size={iconSize} color={iconColor} />
          )}
        </View>
      ) : null}

      {title ? (
        <Text
          adjustsFontSizeToFit={titleSingleLine}
          minimumFontScale={titleSingleLine ? 0.8 : undefined}
          numberOfLines={titleSingleLine ? 1 : undefined}
          style={[styles.title, isFrame && frameStyles.title, titleStyle]}
        >
          {title}
        </Text>
      ) : null}
      {description ? (
        <Text style={[styles.description, isFrame && frameStyles.description]}>{description}</Text>
      ) : null}

      {children ? <View style={styles.body}>{children}</View> : null}

      <View style={styles.actions}>
        {[
          [primaryAction, "primary", BUTTON_STYLES.PRIMARY],
          [secondaryAction, "secondary", BUTTON_STYLES.OUTLINE],
          [tertiaryAction, "tertiary", BUTTON_STYLES.CLEAR],
        ].map(([action, actionKey, defaultStyle]) => {
          if (!action) return null;

          const buttonStyle = action.buttonStyle ?? defaultStyle;
          return (
            <Button
              key={actionKey}
              label={action.label}
              size={action.size ?? BUTTON_SIZES.LARGE}
              buttonStyle={buttonStyle}
              disabled={action.disabled || Boolean(loadingAction && loadingAction !== actionKey)}
              loading={Boolean(action.loadingLabel) && loadingAction === actionKey}
              loadingLabel={action.loadingLabel}
              onPress={() => handleAction(action, actionKey)}
              style={[
                styles.actionButton,
                buttonStyle === BUTTON_STYLES.DANGER && styles.dangerButton,
                isFrame && buttonStyle === BUTTON_STYLES.OUTLINE && frameStyles.outlineButton,
                isFrame && buttonStyle === BUTTON_STYLES.DANGER && frameStyles.dangerButton,
              ]}
              textStyle={styles.actionText}
            />
          );
        })}
      </View>
    </View>
  );

  return (
    <Modal
      visible={visible}
      transparent
      animationType="fade"
      statusBarTranslucent
      onShow={() => Keyboard.dismiss()}
      onRequestClose={loadingAction ? () => {} : onRequestClose}
    >
      <View style={[styles.overlay, showsLoadingOverlay && styles.loadingOverlay]}>
        {showsLoadingOverlay ? (
          <Loading accessibilityLabel="Processando ação" />
        ) : children ? (
          <KeyboardAwareScrollView
            contentContainerStyle={styles.scrollContent}
            style={styles.scroll}
          >
            {card}
          </KeyboardAwareScrollView>
        ) : (
          card
        )}
      </View>
    </Modal>
  );
}

// Valores do PROP 13.19 e do PROP 09.21.
const frameStyles = StyleSheet.create({
  card: { maxWidth: 342, backgroundColor: colors.background.default },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
    marginBottom: 16,
  },
  description: {
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[600],
  },
  outlineButton: { borderWidth: 1.5 },
  dangerButton: {
    backgroundColor: colors.palette.red[700],
    borderColor: colors.palette.red[700],
  },
});

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
    backgroundColor: colors.overlay.modal,
  },
  scroll: { alignSelf: "stretch" },
  scrollContent: {
    flexGrow: 1,
    alignItems: "center",
    justifyContent: "center",
  },
  body: { marginBottom: 16 },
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
    marginBottom: 16,
  },
  // "Pop-Up / Ícone do estado": círculo de 64 atrás do ícone (DEC-078 q7).
  iconCircle: {
    width: 64,
    height: 64,
    borderRadius: 32,
    alignItems: "center",
    justifyContent: "center",
  },
  // Pop-ups dos wireframes (AUTH 05, PROP 02.8, 03.1, 04.6 e afins).
  title: {
    ...fontVariants.montserrat.semiBold,
    fontSize: 24,
    lineHeight: 31,
    color: colors.text.black,
    textAlign: "center",
    marginBottom: 8,
  },
  description: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.text.secondaryAlt,
    textAlign: "center",
    marginBottom: 16,
  },
  actions: {
    gap: 16,
  },
  actionButton: { borderRadius: 12 },
  dangerButton: {
    backgroundColor: colors.wireframe.errorText,
    borderColor: colors.wireframe.errorText,
  },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
});
