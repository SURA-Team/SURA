import { useState } from "react";
import { Modal, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import TextField from "@/components/ui/TextField";
import {
  getInactivationErrorMessage,
  matchesConfirmationName,
} from "@/features/properties/property-inactivation";
import { colors, fontVariants, typography } from "@/theme";

const OVERLAY_PADDING = 24;

/**
 * Confirmação da inativação, no molde da exclusão de repositório do GitHub: o
 * botão vermelho só libera depois que o nome da propriedade é digitado igual.
 *
 * O `AppModal` não serve aqui porque não tem campo nem ação desabilitável, e a
 * fricção proposital é justamente o que distingue esta confirmação das outras.
 *
 * @param {() => Promise<void>} onConfirm faz a inativação. Se rejeitar, o modal
 *   continua aberto e mostra a mensagem; se resolver, quem abriu decide o que
 *   vem depois e fecha o modal.
 */
export default function InactivatePropertyModal({
  visible,
  propertyName,
  onConfirm,
  onRequestClose,
}) {
  const [typedName, setTypedName] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const isConfirmed = matchesConfirmationName(typedName, propertyName);

  function reset() {
    setTypedName("");
    setErrorMessage("");
  }

  function handleClose() {
    // Fechar no meio da requisição deixaria a resposta sem ninguém para ouvir.
    if (isSubmitting) return;

    reset();
    onRequestClose?.();
  }

  async function handleConfirm() {
    if (!isConfirmed || isSubmitting) return;

    setIsSubmitting(true);
    setErrorMessage("");

    try {
      await onConfirm?.();
      reset();
    } catch (error) {
      setErrorMessage(getInactivationErrorMessage(error));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Modal
      animationType="fade"
      onRequestClose={handleClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <View style={styles.overlay}>
        {/* O modal é outra camada: a rolagem da tela de trás não alcança este
            campo, então ele precisa do próprio container para ser centralizado
            acima do teclado, como qualquer outro input do app. */}
        <KeyboardAwareScrollView
          bounces={false}
          contentContainerStyle={styles.scrollContent}
          // O container substitui o `paddingBottom`; o respiro de baixo vem
          // por aqui, e o teclado é somado a ele.
          extraBottomInset={OVERLAY_PADDING}
        >
          <View accessibilityViewIsModal style={styles.card}>
            {/* Aviso, e não erro: é uma pergunta antes de seguir. O peso da ação
                destrutiva fica com o botão vermelho. */}
            <View style={styles.iconContainer}>
              <Icon name="alert" size={64} />
            </View>

            <Text accessibilityRole="header" style={styles.title}>
              Inativar propriedade?
            </Text>
            <Text style={styles.description}>
              <Text style={styles.strong}>{propertyName}</Text> deixa de constar
              como ativa na listagem e para os setores vinculados. Você poderá
              reativá-la depois pela edição.
            </Text>

            <View style={styles.confirmation}>
              <Text style={styles.instruction}>
                Para confirmar, digite{" "}
                <Text selectable style={styles.strong}>
                  {propertyName}
                </Text>{" "}
                no campo abaixo.
              </Text>
              <TextField
                autoCapitalize="none"
                autoComplete="off"
                autoCorrect={false}
                editable={!isSubmitting}
                // Sem dizer a regra, quem digitasse um espaço a mais veria o
                // botão desabilitado sem entender por quê.
                hint="Maiúsculas e minúsculas não fazem diferença; letras, acentos e espaços precisam ser os mesmos."
                label="Nome da propriedade"
                onChangeText={(text) => {
                  setTypedName(text);
                  if (errorMessage) setErrorMessage("");
                }}
                onSubmitEditing={handleConfirm}
                placeholder={propertyName}
                returnKeyType="done"
                spellCheck={false}
                value={typedName}
              />
            </View>

            {errorMessage ? (
              <Text
                accessibilityLiveRegion="polite"
                accessibilityRole="alert"
                style={styles.errorText}
              >
                {errorMessage}
              </Text>
            ) : null}

            <View style={styles.actions}>
              <Button
                accessibilityHint={
                  isConfirmed
                    ? undefined
                    : "Digite o nome da propriedade para habilitar"
                }
                buttonStyle={BUTTON_STYLES.DANGER}
                disabled={!isConfirmed}
                label="Inativar propriedade"
                loading={isSubmitting}
                onPress={handleConfirm}
                size={BUTTON_SIZES.LARGE}
              />
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                disabled={isSubmitting}
                label="Cancelar"
                onPress={handleClose}
                size={BUTTON_SIZES.LARGE}
              />
            </View>
          </View>
        </KeyboardAwareScrollView>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: { flex: 1, backgroundColor: colors.overlay.modal },
  // `flexGrow` com centro: com o teclado aberto o container soma a altura dele
  // ao padding de baixo, e o cartão se recentra na faixa que sobra acima.
  scrollContent: {
    flexGrow: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: OVERLAY_PADDING,
  },
  card: {
    width: "100%",
    maxWidth: 380,
    padding: 24,
    gap: 12,
    borderRadius: 28,
    backgroundColor: colors.surface.modal,
  },
  // Mesmo tamanho e posição do ícone do `AppModal`, para os modais do app
  // parecerem da mesma família.
  iconContainer: { alignItems: "center", justifyContent: "center" },
  title: {
    ...typography.h4,
    ...fontVariants.montserrat.bold,
    color: colors.text.black,
    textAlign: "center",
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondaryAlt,
    textAlign: "center",
  },
  strong: { ...fontVariants.inter.bold, color: colors.text.input },
  confirmation: {
    marginTop: 4,
    paddingTop: 16,
    gap: 10,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
  },
  instruction: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
  },
  actions: { marginTop: 4, gap: 10 },
});
