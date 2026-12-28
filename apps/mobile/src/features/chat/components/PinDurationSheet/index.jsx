import { useContext, useState } from "react";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { PIN_DURATION } from "@/services/chat/chat-types";
import { colors, fontVariants } from "@/theme";

const NO_INSETS = Object.freeze({ top: 0, right: 0, bottom: 0, left: 0 });

// Opções do CHAT 34.03, na ordem do frame (DEC-018 q3).
const OPTIONS = Object.freeze([
  { value: PIN_DURATION.ONE_DAY, icon: "clock-regular", label: "24 horas" },
  { value: PIN_DURATION.SEVEN_DAYS, icon: "calendar", label: "7 dias" },
  { value: PIN_DURATION.ALWAYS, icon: "pin", label: "Sempre", description: "Até alguém desafixar" },
]);

// O frame abre com "7 dias" marcado.
const DEFAULT_DURATION = PIN_DURATION.SEVEN_DAYS;

/**
 * "Fixar por quanto tempo?" (SPEC-034, T034; CHAT 34.03, cenário 1.8): folha
 * com 24 horas, 7 dias e "Sempre", e o "Fixar".
 *
 * `onConfirm(duration)` faz a fixação; enquanto a promessa corre, o "Fixar"
 * mostra o carregamento. Quem usa fecha a folha e trata a recusa (CHAT 34.04).
 *
 * @param {object} props
 * @param {boolean} props.visible
 * @param {(duration: string) => Promise<unknown>} props.onConfirm
 * @param {() => void} props.onClose
 */
export default function PinDurationSheet({ visible, onConfirm, onClose }) {
  // Sem o provedor (testes), a folha usa só o espaço do frame.
  const insets = useContext(SafeAreaInsetsContext) ?? NO_INSETS;
  const [duration, setDuration] = useState(DEFAULT_DURATION);
  const [submitting, setSubmitting] = useState(false);

  const [wasVisible, setWasVisible] = useState(visible);

  // Cada abertura começa no padrão do frame.
  if (visible !== wasVisible) {
    setWasVisible(visible);
    if (visible) {
      setDuration(DEFAULT_DURATION);
      setSubmitting(false);
    }
  }

  async function confirm() {
    if (submitting) return;

    setSubmitting(true);
    try {
      await onConfirm?.(duration);
    } catch {
      // A recusa é tratada por quem usa; a folha só volta a aceitar o toque.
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
            Fixar por quanto tempo?
          </Text>
          <Text style={styles.subtitle}>
            A mensagem fica no topo para todos e sai sozinha ao fim do prazo. Até 3 por conversa.
          </Text>
          {OPTIONS.map((option) => {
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
            label="Fixar"
            loading={submitting}
            loadingLabel="Fixando…"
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

/**
 * "Já há 3 mensagens fixadas" (SPEC-034, T034; CHAT 34.04, cenário 1.7): a
 * recusa `PINNED_MESSAGES_LIMIT_REACHED`, com "Ver mensagens fixadas". O ícone
 * fica no círculo de fundo do frame ("Pop-Up / Ícone do estado", DEC-078 q7;
 * Suricato ef322258, 031-11).
 */
export function PinLimitNotice({ visible, onOpenPinnedList, onClose }) {
  return (
    <AppModal
      description="Desafixe uma delas para fixar esta mensagem."
      iconBackgroundColor={colors.palette.yellow[50]}
      iconColor={colors.palette.grey[500]}
      iconName="alert-triangle"
      iconSize={32}
      onRequestClose={onClose}
      primaryAction={{ label: "Ver mensagens fixadas", onPress: onOpenPinnedList }}
      secondaryAction={{ label: "Cancelar", onPress: () => {} }}
      title="Já há 3 mensagens fixadas"
      variant="frame"
      visible={visible}
    />
  );
}

// Valores do CHAT 34.03.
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
    paddingVertical: 12,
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
