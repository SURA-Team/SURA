import { StyleSheet, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";

// Texto da DEC-031 q3 (mesma resposta da DEC-029 q5). Os textos próprios de cada
// frame (CARG 07.13, 07.26, 07.34 e 07.42) não valem (SPEC-007, D8).
export const JOB_TITLE_OFFLINE_MESSAGE = "Sem conexão. Verifique a internet e tente novamente.";

/**
 * Faixa de sem conexão das telas de cargo (SPEC-007, D8): aparece no topo do
 * conteúdo depois de uma falha de rede, e o que já estava na tela continua
 * nela. O aviso é anunciado a tecnologias assistivas pelo `InlineAlert`.
 *
 * Só das telas de cargo: a SPEC-006 decide se a de setores é a mesma (D8).
 *
 * @param {() => void} onRetry repete o que falhou ("Tentar novamente").
 */
export default function JobTitleOfflineBanner({ onRetry, style }) {
  return (
    <View style={[styles.banner, style]}>
      <InlineAlert title={JOB_TITLE_OFFLINE_MESSAGE} tone={ALERT_TONES.WARNING} />
      <Button
        buttonStyle={BUTTON_STYLES.CLEAR}
        label="Tentar novamente"
        onPress={onRetry}
        size={BUTTON_SIZES.SMALL}
        style={styles.retry}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  banner: { gap: 4 },
  retry: { alignSelf: "flex-start" },
});
