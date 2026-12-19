import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import TextField from "@/components/ui/TextField";
import { GRANT_REASON_MAX_LENGTH } from "@/features/files/folder-access-model";
import { colors, fontVariants } from "@/theme";

export const EMERGENCY_REASON_ERROR = "Informe o motivo para abrir o acesso.";

// O frame nomeia a unidade ("do setor Financeiro"), mas o `admin`, negado na
// pasta, não recebe a unidade dona: o texto usa o genérico do ARQ 02.35.
const RULES = [
  { icon: "clock-outline", text: "O acesso abre na hora e vale 1 hora. Não dá para estender." },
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
            <Icon color={colors.palette.yellow[700]} name={rule.icon} size={16} />
            <Text style={styles.ruleText}>{rule.text}</Text>
          </View>
        ))}
      </View>
      <View style={styles.card}>
        <TextField
          error={error}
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
    gap: 10,
    padding: 14,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.palette.yellow[500],
    backgroundColor: colors.palette.yellow[50],
  },
  rule: { flexDirection: "row", gap: 8 },
  ruleText: { ...fontVariants.inter.regular, flex: 1, fontSize: 13, color: colors.palette.grey[900] },
  card: {
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
  },
});
