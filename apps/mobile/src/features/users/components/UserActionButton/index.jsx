import { StyleSheet } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import { colors, fontVariants } from "@/theme";

/**
 * Botão das telas de usuários revisadas (USR 15.01 a 15.16): 48 de altura, raio
 * 12 e Inter 16. De contorno por padrão; preenchido com `primary`.
 *
 * `busy`: fica sem toque, cinza, com o texto do que está em curso, como o
 * "Carregando…" do USR 15.05.
 * `compact`: só a largura do texto, como nos blocos de estado (USR 15.11).
 */
export default function UserActionButton({ primary = false, busy = false, compact = false, ...props }) {
  return (
    <Button
      {...props}
      accessibilityState={{ busy, disabled: busy }}
      buttonStyle={primary ? BUTTON_STYLES.PRIMARY : BUTTON_STYLES.OUTLINE}
      disabled={busy}
      size={BUTTON_SIZES.LARGE}
      style={[
        styles.button,
        compact && styles.compact,
        !primary && styles.outline,
        busy && styles.busy,
      ]}
      textStyle={[styles.text, busy && styles.busyText]}
    />
  );
}

const styles = StyleSheet.create({
  button: { borderRadius: 12 },
  compact: { alignSelf: "center", paddingHorizontal: 28 },
  outline: { borderWidth: 1.5, backgroundColor: colors.surface.default },
  busy: { opacity: 1, borderColor: colors.palette.grey[200] },
  text: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  busyText: { color: colors.palette.grey[400] },
});
