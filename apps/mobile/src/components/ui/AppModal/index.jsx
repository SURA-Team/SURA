import { Children, useEffect, useRef, useState } from "react";
import { Keyboard, Modal, Platform, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, {
  BUTTON_DISABLED_APPEARANCES,
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import { colors, fontVariants, typography } from "@/theme";

export const APP_MODAL_APPEARANCES = Object.freeze({
  DEFAULT: "default",
  // Pop-ups dos frames de cargo (CARG 07.25 e 07.35 a 07.41; SPEC-007, D18):
  // 16 entre todos os itens, título em #131927, texto em #4D5461, contorno de
  // 1,5, vermelho #A9302D na ação destrutiva e, durante a ação, os botões em
  // cinza.
  FRAME: "frame",
});

// Cor do ícone de aviso quando a tela não pede uma.
const NOTICE_COLORS = Object.freeze({
  "check-circle": "#3DA755",
  "x-circle": "#D93E39",
  "alert-triangle": "#E89B00",
  "wifi-off": "#EE443F",
});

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
 * Com `iconBackground`, o ícone fica num disco dessa cor, como nos frames de
 * cargo (CARG 07.25, 07.36 e 07.41); `titleStyle` troca a fonte do título.
 * `iconBackgroundColor` é o mesmo que `iconBackground` (nome usado pelos pop-ups
 * do Chat e dos Arquivos); com `titleSingleLine`, o título fica numa linha e
 * encolhe até 80% para caber em telas mais estreitas que o frame.
 * `loadingLook` (`{ iconName, iconColor, iconBackground }`) troca o ícone
 * enquanto uma ação com `loadingLabel` está em andamento (CARG 07.37).
 * `appearance`: `APP_MODAL_APPEARANCES` (frames de cargo).
 *
 * @param {boolean} [keepKeyboardOpen] para o aviso cujo campo já abre com o foco.
 *   Sem ele, ao abrir, o aviso fecha o teclado do campo que ficou atrás.
 * @param {"default" | "frame"} [variant] `frame` segue os pop-ups das páginas
 *   SPEC 009 e SPEC 013 do Figma (PROP 09.21, 13.14, 13.17, 13.18 e 13.27):
 *   largura de 342, título em Inter 22, frase em cinza 600, 16 entre os
 *   blocos e botões contornados com borda de 1,5. O ícone num círculo de fundo
 *   é um Retoque à parte (DEC-078, q7).
 * @param {string} [iconBackgroundColor] opcional: desenha o ícone num círculo
 *   de 64 com esta cor de fundo ("Pop-Up / Ícone do estado", DEC-078 q7; CHAT
 *   31.08 e 31.09; TAR 36.25). Sem ela, o ícone fica sem círculo, como antes.
 * @param {string | null} [busyLabel] carregamento que pode terminar num aviso. Com texto, a
 *   janela fica aberta só com o indicador, e o texto é o rótulo dele para o leitor de tela;
 *   sem texto e com `visible`, o cartão entra na mesma janela. Em duas janelas, no iPhone, a
 *   do aviso não abre enquanto a do indicador fecha (AJUSTE-040).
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
  keepKeyboardOpen = false,
  iconBackground,
  loadingLook,
  appearance = APP_MODAL_APPEARANCES.DEFAULT,
  variant = "default",
  busyLabel,
  children,
}) {
  // Os frames de cargo usam `appearance`; os das SPEC 009 e 013, `variant`.
  const isFrame = appearance === APP_MODAL_APPEARANCES.FRAME;
  const isVariantFrame = variant === "frame";
  // `null`, `false` e listas só com eles não contam: sem conteúdo, o bloco e a
  // margem dele não aparecem (VINC 11.02).
  const hasBody = Children.toArray(children).length > 0;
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

  // Ao fechar, a janela some com o que mostrava: sem isto, no iPhone, um cartão vazio piscaria.
  const [shownBusyLabel, setShownBusyLabel] = useState(busyLabel);
  if ((busyLabel || visible) && shownBusyLabel !== busyLabel) setShownBusyLabel(busyLabel);
  const loadingText =
    shownBusyLabel || (loadingAction && !loadingAsButton ? "Processando ação" : null);

  const look = loadingAsButton && loadingLook ? loadingLook : null;
  const shownIconName = look?.iconName ?? iconName;
  const shownIconColor = look?.iconColor ?? iconColor ?? NOTICE_COLORS[shownIconName];
  const shownIconBackground = look?.iconBackground ?? iconBackground ?? iconBackgroundColor;

  const card = (
    <View
      accessibilityRole="alert"
      accessibilityLabel={title}
      style={[styles.card, isVariantFrame && variantFrameStyles.card]}
    >
      {shownIconName ? (
        <View style={styles.iconContainer}>
          {shownIconBackground ? (
            <View
              testID="app-modal-icon-circle"
              style={[styles.iconDisc, { backgroundColor: shownIconBackground }]}
            >
              <Icon name={shownIconName} size={iconSize} color={shownIconColor} />
            </View>
          ) : (
            <Icon name={shownIconName} size={iconSize} color={shownIconColor} />
          )}
        </View>
      ) : null}

      {title ? (
        <Text
          adjustsFontSizeToFit={titleSingleLine}
          minimumFontScale={titleSingleLine ? 0.8 : undefined}
          numberOfLines={titleSingleLine ? 1 : undefined}
          style={[
            styles.title,
            titleStyle,
            isVariantFrame && variantFrameStyles.title,
            isFrame && frameStyles.title,
          ]}
        >
          {title}
        </Text>
      ) : null}
      {description ? (
        <Text
          style={[
            styles.description,
            isVariantFrame && variantFrameStyles.description,
            isFrame && frameStyles.description,
          ]}
        >
          {description}
        </Text>
      ) : null}

      {hasBody ? <View style={styles.body}>{children}</View> : null}

      <View style={styles.actions}>
        {[
          [primaryAction, "primary", BUTTON_STYLES.PRIMARY],
          [secondaryAction, "secondary", BUTTON_STYLES.OUTLINE],
          [tertiaryAction, "tertiary", BUTTON_STYLES.CLEAR],
        ].map(([action, actionKey, defaultStyle]) => {
          if (!action) return null;

          const buttonStyle = action.buttonStyle ?? defaultStyle;
          const isDisabled =
            action.disabled || (loadingAsButton && loadingAction !== actionKey);
          const isBusy = loadingAsButton && loadingAction === actionKey;
          // CARG 07.37: nos frames, o botão indisponível ou em andamento fica
          // cinza, sem esmaecer; o contorno fica só com a borda e o texto cinza.
          const isFrameOutlineDisabled =
            isFrame && isDisabled && buttonStyle === BUTTON_STYLES.OUTLINE;
          const isFrameGrey =
            isFrame && (isDisabled || isBusy) && buttonStyle !== BUTTON_STYLES.OUTLINE;

          return (
            <Button
              key={actionKey}
              label={action.label}
              size={action.size ?? BUTTON_SIZES.LARGE}
              buttonStyle={buttonStyle}
              disabled={isDisabled}
              disabledAppearance={
                isFrame && buttonStyle !== BUTTON_STYLES.OUTLINE
                  ? BUTTON_DISABLED_APPEARANCES.NEUTRAL
                  : BUTTON_DISABLED_APPEARANCES.FADED
              }
              loading={isBusy}
              loadingLabel={action.loadingLabel}
              onPress={() => handleAction(action, actionKey)}
              style={[
                styles.actionButton,
                buttonStyle === BUTTON_STYLES.DANGER && !isFrameGrey && styles.dangerButton,
                isVariantFrame && buttonStyle === BUTTON_STYLES.OUTLINE && variantFrameStyles.outlineButton,
                isVariantFrame &&
                  buttonStyle === BUTTON_STYLES.DANGER &&
                  variantFrameStyles.dangerButton,
                isFrame && buttonStyle === BUTTON_STYLES.OUTLINE && frameStyles.outlineButton,
                isFrame &&
                  buttonStyle === BUTTON_STYLES.DANGER &&
                  !isFrameGrey &&
                  frameStyles.dangerButton,
                isFrameOutlineDisabled && frameStyles.outlineDisabled,
              ]}
              textStyle={[
                styles.actionText,
                isFrameOutlineDisabled && frameStyles.outlineDisabledText,
              ]}
            />
          );
        })}
      </View>
    </View>
  );

  return (
    <Modal
      visible={busyLabel ? true : visible}
      transparent
      // No iPhone, fechar no meio da animação de abrir não tem efeito, e o carregamento pode
      // acabar antes dela. No Android, trocar a animação recriaria a janela.
      animationType={busyLabel && Platform.OS === "ios" ? "none" : "fade"}
      statusBarTranslucent
      onShow={keepKeyboardOpen ? undefined : () => Keyboard.dismiss()}
      onRequestClose={loadingAction || busyLabel ? () => {} : onRequestClose}
    >
      <View
        style={[
          styles.overlay,
          isFrame && frameStyles.overlay,
          loadingText && styles.loadingOverlay,
        ]}
      >
        {loadingText ? (
          <Loading accessibilityLabel={loadingText} />
        ) : children ? (
          // Quem passa `children` tem a rolagem mesmo sem conteúdo agora: com a
          // letra do sistema grande, só o texto já pode passar da tela.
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
// `variant="frame"` (SPEC 009 e SPEC 013).
const variantFrameStyles = StyleSheet.create({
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
    // No app, a letra ocupa um pouco mais que no Figma: sem esta folga, o texto do TAR
    // 36.25, que lá enche a linha, ganha uma linha a mais. Só 1 de cada lado: com mais,
    // outros pop-ups quebram a linha fora do lugar do frame, como o USR 15.31.
    marginHorizontal: -1,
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

// `APP_MODAL_APPEARANCES.FRAME` (CARG 07.25 e 07.35 a 07.41).
const frameStyles = StyleSheet.create({
  overlay: { backgroundColor: colors.frames.scrim },
  title: { color: colors.palette.grey[900], marginBottom: 16 },
  description: { color: colors.palette.grey[600] },
  outlineButton: { borderWidth: 1.5 },
  dangerButton: {
    backgroundColor: colors.palette.red[700],
    borderColor: colors.palette.red[700],
  },
  outlineDisabled: { opacity: 1, borderColor: colors.palette.grey[200] },
  outlineDisabledText: { color: colors.palette.grey[400] },
});
