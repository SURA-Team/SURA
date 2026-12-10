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
 * Uma ação com `disabled` aparece desabilitada. `tertiaryAction` é um link
 * abaixo dos botões, como "Cadastrar outra propriedade" (PROP 02.8).
 *
 * Com `iconBackground`, o ícone fica num disco dessa cor, como nos frames de
 * cargo (CARG 07.25, 07.36 e 07.41); `titleStyle` troca a fonte do título.
 */
export default function AppModal({
  visible,
  iconName,
  iconSize = 64,
  iconColor,
  title,
  description,
  primaryAction,
  secondaryAction,
  tertiaryAction,
  onRequestClose,
  iconBackground,
  titleStyle,
  children,
}) {
  const [loadingAction, setLoadingAction] = useState(null);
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

  // A ação em andamento com `loadingLabel` mantém o pop-up na tela, com o botão
  // em andamento e os outros indisponíveis (SPEC-007, CARG 07.37). Sem ele, o
  // pop-up dá lugar ao indicador de carregamento, como antes.
  const loadingAsButton = Boolean(
    loadingAction &&
      { primary: primaryAction, secondary: secondaryAction, tertiary: tertiaryAction }[
        loadingAction
      ]?.loadingLabel,
  );

  const card = (
    <View
      accessibilityRole="alert"
      accessibilityLabel={title}
      style={styles.card}
    >
      {iconName ? (
        <View style={styles.iconContainer}>
          {iconBackground ? (
            <View style={[styles.iconDisc, { backgroundColor: iconBackground }]}>
              <Icon name={iconName} size={iconSize} color={iconColor} />
            </View>
          ) : (
            <Icon name={iconName} size={iconSize} color={iconColor} />
          )}
        </View>
      ) : null}

      {title ? <Text style={[styles.title, titleStyle]}>{title}</Text> : null}
      {description ? (
        <Text style={styles.description}>{description}</Text>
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
              disabled={action.disabled || (loadingAsButton && loadingAction !== actionKey)}
              loading={loadingAsButton && loadingAction === actionKey}
              loadingLabel={action.loadingLabel}
              onPress={() => handleAction(action, actionKey)}
              style={[
                styles.actionButton,
                buttonStyle === BUTTON_STYLES.DANGER && styles.dangerButton,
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
      <View style={[styles.overlay, loadingAction && !loadingAsButton && styles.loadingOverlay]}>
        {loadingAction && !loadingAsButton ? (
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
  iconDisc: {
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
