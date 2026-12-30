import { StyleSheet } from "react-native";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import { colors } from "@/theme";

export { ALERT_TONES };

/**
 * Alerta das telas do autocadastro, como nos frames da SPEC-017: o de erro com
 * ⊗ e o texto em vermelho (USR 17.06, 17.14, 17.16, 17.19, 17.22 e 17.24) e o
 * informativo com "i" (USR 17.15). O aviso do USR 17.20 fica em `RegistrationDone`.
 */
export default function RegistrationAlert({ tone = ALERT_TONES.INFO, ...props }) {
  const isDanger = tone === ALERT_TONES.DANGER;

  return (
    <InlineAlert
      {...props}
      descriptionStyle={isDanger ? styles.dangerText : undefined}
      icon={isDanger ? "x-circle" : tone === ALERT_TONES.INFO ? "info" : undefined}
      titleStyle={isDanger ? styles.dangerText : styles.infoTitle}
      tone={tone}
    />
  );
}

const styles = StyleSheet.create({
  dangerText: { color: colors.status.danger },
  infoTitle: { color: colors.brand.deep },
});
