import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

// Texto da DEC-031 q3 (mesma resposta da DEC-029 q5). Os textos próprios de cada
// frame (CARG 07.13, 07.26, 07.34 e 07.42) não valem (SPEC-007, D8).
export const JOB_TITLE_OFFLINE_MESSAGE = "Sem conexão. Verifique a internet e tente novamente.";

/**
 * Faixa de sem conexão das telas de cargo (SPEC-007, D8): aparece no topo da
 * tela depois de uma falha de rede, e o que já estava na tela continua nela.
 * Segue o desenho dos frames CARG 07.13, 07.26, 07.34 e 07.42: faixa escura,
 * ícone de wi-fi cortado e **Tentar novamente** dentro dela; só o texto é o da
 * DEC-031 q3. O aviso é anunciado a tecnologias assistivas.
 *
 * Só das telas de cargo: a SPEC-006 decide se a de setores é a mesma (D8).
 *
 * @param {() => void} onRetry repete o que falhou ("Tentar novamente").
 */
export default function JobTitleOfflineBanner({ onRetry, style }) {
  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole="alert"
      style={[styles.banner, style]}
    >
      <Icon color={colors.text.onBrand} name="wifi-off" size={18} />
      <View style={styles.texts}>
        <Text style={styles.message}>{JOB_TITLE_OFFLINE_MESSAGE}</Text>
        <Button
          buttonStyle={BUTTON_STYLES.CLEAR}
          label="Tentar novamente"
          onPress={onRetry}
          size={BUTTON_SIZES.SMALL}
          style={styles.retry}
          textStyle={styles.retryText}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.grey[600],
  },
  texts: { flex: 1, alignItems: "flex-start", gap: 2 },
  message: {
    ...fontVariants.inter.medium,
    fontSize: 14,
    lineHeight: 18,
    color: colors.text.onBrand,
  },
  // O Button estica por padrão; no frame o link fica à esquerda, embaixo do texto.
  retry: { alignSelf: "flex-start", minHeight: 0, paddingHorizontal: 0, paddingVertical: 2 },
  retryText: { ...fontVariants.inter.semiBold, fontSize: 14, color: colors.text.onBrand },
});
