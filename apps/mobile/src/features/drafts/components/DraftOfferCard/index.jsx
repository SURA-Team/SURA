import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";
import { StyleSheet, Text, View } from "react-native";
import { OFFER_ACTION, OFFER_FOOTER, OFFER_TITLE } from "../../draft-messages";

/**
 * Aviso "Continuar de onde parou?" no topo do cadastro (PROP 14.01; SPEC-014,
 * FR-006). Não tem botão de fechar: começar a preencher descarta o rascunho
 * (FR-007).
 *
 * @param {string} body texto com o nome, a data e a hora (`OFFER_BODY`).
 * @param {() => void} onAccept "Continuar de onde parou".
 */
export default function DraftOfferCard({ body, onAccept, disabled = false }) {
  return (
    <View accessibilityRole="summary" style={styles.card}>
      <View style={styles.header}>
        <Icon color={colors.brand.primary} name="file-text" size={20} />
        <Text accessibilityRole="header" style={styles.title}>
          {OFFER_TITLE}
        </Text>
      </View>
      <Text style={styles.body}>{body}</Text>
      <Button
        buttonStyle={BUTTON_STYLES.OUTLINE}
        disabled={disabled}
        label={OFFER_ACTION}
        onPress={onAccept}
        size={BUTTON_SIZES.LARGE}
        style={styles.action}
      />
      <Text style={styles.footer}>{OFFER_FOOTER}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    gap: 12,
    padding: 16,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border.lavenderStrong,
    backgroundColor: colors.surface.tint,
  },
  header: { flexDirection: "row", alignItems: "center", gap: 8 },
  title: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.text.heading, flex: 1 },
  body: { ...fontVariants.inter.regular, fontSize: 14, lineHeight: 20, color: colors.text.primary },
  action: { alignSelf: "stretch" },
  footer: { ...fontVariants.inter.regular, fontSize: 12, lineHeight: 18, color: colors.text.secondary },
});
