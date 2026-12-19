import { useContext, useState } from "react";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { DEFAULT_MUTE_DURATION, MUTE_OPTIONS } from "@/features/chat/mute-presentation";
import { colors, fontVariants } from "@/theme";

const NO_INSETS = Object.freeze({ top: 0, right: 0, bottom: 0, left: 0 });

/**
 * "Silenciar conversa" (SPEC-028, T021; CHAT 28.05, cenário 3.1): folha com
 * "Por 8 horas", "Por 1 semana" e "Sempre", o "Silenciar" e o "Cancelar". Cada
 * abertura começa em "Por 8 horas", como o frame.
 *
 * `onConfirm(duration)` silencia; enquanto a promessa corre, o "Silenciar"
 * mostra o carregamento. Quem usa fecha a folha; na recusa, ela volta a
 * aceitar o toque.
 *
 * @param {object} props
 * @param {boolean} props.visible
 * @param {(duration: string) => Promise<unknown>} props.onConfirm
 * @param {() => void} props.onClose
 */
export default function MuteDurationSheet({ visible, onConfirm, onClose }) {
  // Sem o provedor (testes), a folha usa só o espaço do frame.
  const insets = useContext(SafeAreaInsetsContext) ?? NO_INSETS;
  const [duration, setDuration] = useState(DEFAULT_MUTE_DURATION);
  const [submitting, setSubmitting] = useState(false);
  const [wasVisible, setWasVisible] = useState(visible);

  if (visible !== wasVisible) {
    setWasVisible(visible);
    if (visible) {
      setDuration(DEFAULT_MUTE_DURATION);
      setSubmitting(false);
    }
  }

  async function confirm() {
    if (submitting) return;

    setSubmitting(true);
    try {
      await onConfirm?.(duration);
    } catch {
      // A recusa fica com quem usa; a folha só volta a aceitar o toque.
    } finally {
      setSubmitting(false);
    }
  }

  const close = submitting ? () => {} : onClose;

  return (
    <Modal animationType="fade" onRequestClose={close} statusBarTranslucent transparent visible={visible}>
      <Pressable accessibilityLabel="Fechar" onPress={close} style={styles.overlay}>
        <Pressable
          accessibilityRole="radiogroup"
          onPress={() => {}}
          style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 32) }]}
        >
          <View style={styles.handle} />
          <Text accessibilityRole="header" style={styles.title}>
            Silenciar conversa
          </Text>
          <Text style={styles.subtitle}>
            Você não recebe notificação de mensagens comuns. Você ainda é avisado quando alguém mencionar você ou usar @todos.
          </Text>
          {MUTE_OPTIONS.map((option) => {
            const checked = option.value === duration;

            return (
              <Pressable
                accessibilityHint={option.description}
                accessibilityLabel={option.label}
                accessibilityRole="radio"
                accessibilityState={{ checked, disabled: submitting }}
                disabled={submitting}
                key={option.value}
                onPress={() => setDuration(option.value)}
                style={({ pressed }) => [styles.option, pressed && styles.pressed]}
              >
                <Icon color={colors.palette.primary[600]} name={option.icon} size={20} />
                <View style={styles.texts}>
                  <Text style={styles.label}>{option.label}</Text>
                  {option.description ? <Text style={styles.description}>{option.description}</Text> : null}
                </View>
                <View style={[styles.radio, checked && styles.radioChecked]}>
                  {checked ? <View style={styles.radioDot} /> : null}
                </View>
              </Pressable>
            );
          })}
          <Button
            buttonStyle={BUTTON_STYLES.PRIMARY}
            label="Silenciar"
            loading={submitting}
            onPress={confirm}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
            textStyle={styles.buttonText}
          />
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            disabled={submitting}
            label="Cancelar"
            onPress={onClose}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
            textStyle={styles.buttonText}
          />
        </Pressable>
      </Pressable>
    </Modal>
  );
}

// Valores do CHAT 28.05, os mesmos da folha de fixar (CHAT 34.03).
const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: "rgba(19, 25, 39, 0.5)",
  },
  sheet: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    alignItems: "stretch",
    gap: 6,
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    alignSelf: "center",
    borderRadius: 2,
    backgroundColor: colors.palette.grey[300],
  },
  title: {
    fontSize: 18,
    lineHeight: 26,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  subtitle: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  option: {
    minHeight: 44,
    flexDirection: "row",
    alignItems: "center",
    gap: 14,
    paddingHorizontal: 4,
    paddingVertical: 13,
  },
  texts: { flex: 1, gap: 2 },
  label: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[900],
  },
  description: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  radio: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 2,
    borderRadius: 12,
    borderColor: colors.palette.grey[400],
  },
  radioChecked: { borderColor: colors.palette.primary[600] },
  radioDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.palette.primary[600],
  },
  button: { borderRadius: 12 },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  pressed: { opacity: 0.72 },
});
