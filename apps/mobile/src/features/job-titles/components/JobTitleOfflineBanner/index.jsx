import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

const RETRY_HIT_SLOP = { top: 13, bottom: 13, left: 4, right: 4 };

// Texto de cada faixa, como no frame da tela (DEC-096 q3, que substitui o texto
// único da DEC-031 q3 e da DEC-029 q5).
export const JOB_TITLE_OFFLINE_MESSAGES = Object.freeze({
  // CARG 07.13: lista, com Tentar novamente.
  list: "Sem internet. Sua busca continua aqui.",
  // CARG 07.26: cadastro, sem botão; a faixa sai sozinha quando a conexão volta.
  // Sem a frase "O rascunho continua salvo" do frame: o rascunho não é
  // implementado nesta spec (spec.md, Clarificações, sessão 2026-12-10).
  form: "Sem internet. Você pode cadastrar quando a internet voltar.",
  // CARG 07.34: detalhe, com Tentar novamente.
  detail: "Sem internet. Você está vendo os últimos dados carregados.",
  // CARG 07.42: inativação, com Tentar novamente.
  inactivation: "Sem internet. Não foi possível inativar e nada foi alterado.",
});

/**
 * Faixa de sem conexão das telas de cargo (SPEC-007, D8): aparece no topo da
 * tela depois de uma falha de rede, e o que já estava na tela continua nela.
 * Segue os frames CARG 07.13, 07.26, 07.34 e 07.42: faixa escura, ícone de
 * wi-fi cortado, o texto da tela e **Tentar novamente** só quando o frame o
 * mostra (`onRetry`). O aviso é anunciado a tecnologias assistivas.
 *
 * @param {string} message texto da faixa (`JOB_TITLE_OFFLINE_MESSAGES`).
 * @param {() => void} [onRetry] repete o que falhou; sem ele, não há botão.
 */
export default function JobTitleOfflineBanner({ message, onRetry, style }) {
  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole="alert"
      style={[styles.banner, style]}
    >
      <Icon color={colors.text.onBrand} name="wifi-off" size={20} />
      <View style={styles.texts}>
        <Text style={styles.message}>{message}</Text>
        {onRetry ? (
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            // Só a linha do texto, como no frame; a área de toque passa de 44.
            hitSlop={RETRY_HIT_SLOP}
            label="Tentar novamente"
            onPress={onRetry}
            size={BUTTON_SIZES.SMALL}
            style={styles.retry}
            textStyle={styles.retryText}
          />
        ) : null}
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
  texts: { flex: 1, alignItems: "flex-start", gap: 4 },
  // Texto de 13, como nas faixas dos frames (CARG 07.13 e 07.34).
  message: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.onBrand,
  },
  // O Button estica por padrão; no frame o link fica à esquerda, embaixo do texto.
  retry: {
    alignSelf: "flex-start",
    height: undefined,
    minHeight: 0,
    paddingHorizontal: 0,
    paddingVertical: 0,
  },
  retryText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.onBrand,
  },
});
