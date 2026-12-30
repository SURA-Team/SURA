import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { GRANT_REASON_MAX_LENGTH } from "@/features/files/folder-access-model";
import { colors, fontVariants } from "@/theme";

export const EMERGENCY_REASON_ERROR = "Informe o motivo para abrir o acesso.";

// O frame nomeia a unidade ("do setor Financeiro"), mas o `admin`, negado na
// pasta, não recebe a unidade dona: o texto usa o genérico do ARQ 02.35.
const RULES = [
  { icon: "clock", text: "O acesso abre na hora e vale 1 hora. Não dá para estender." },
  { icon: "bell", text: "Os responsáveis da unidade são avisados." },
  { icon: "shield", text: "A abertura, o motivo e cada arquivo aberto ficam registrados." },
];

/**
 * Motivo do acesso de emergência do `admin` (ARQ 02.36 a 02.39; US5, FR-011).
 * O motivo é obrigatório (ARQ 02.37); a falha mantém o que foi escrito (ARQ 02.39).
 */
export default function EmergencyAccessForm({ reason, onChangeReason, error, failed }) {
  return (
    <>
      {failed ? (
        <InlineAlert description="Não foi possível abrir o acesso agora. Nada foi aberto." tone={ALERT_TONES.DANGER} />
      ) : null}
      <View style={styles.rules}>
        {RULES.map((rule) => (
          <View key={rule.icon} style={styles.rule}>
            <Icon color={colors.wireframe.stateWarningIcon} name={rule.icon} size={16} />
            <Text style={styles.ruleText}>{rule.text}</Text>
          </View>
        ))}
      </View>
      <View style={styles.card}>
        <TextField
          appearance={FIELD_APPEARANCES.FRAME}
          error={error}
          frameInputStyle={styles.reason}
          label="MOTIVO"
          maxLength={GRANT_REASON_MAX_LENGTH}
          multiline
          onChangeText={onChangeReason}
          placeholder="Descreva a manutenção que precisa fazer"
          value={reason}
        />
      </View>
    </>
  );
}

const styles = StyleSheet.create({
  rules: {
    gap: 8,
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.wireframe.warningNoticeBorder,
    backgroundColor: colors.wireframe.warningNoticeSurface,
  },
  rule: { flexDirection: "row", gap: 8 },
  ruleText: { ...fontVariants.inter.regular, flex: 1, fontSize: 13, lineHeight: 19, color: colors.palette.grey[900] },
  card: {
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  // Três linhas de texto, como no ARQ 02.36.
  reason: { minHeight: 97 },
});
