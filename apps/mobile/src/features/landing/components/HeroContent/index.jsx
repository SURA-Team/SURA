import { StyleSheet, Text, View } from "react-native";
import Button, {
  BUTTON_CONTENTS,
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import { colors, fontVariants, typography } from "@/theme";

export default function HeroContent({ onContinue }) {
  return (
    <View>
      <Text style={styles.eyebrow}>TUDO EM UM SÓ LUGAR</Text>
      <Text style={styles.title}>{"Informação fácil\npara o seu dia a dia."}</Text>
      <Text style={styles.description}>
        Encontre o que precisa e acompanhe o que acontece na Rede Andrade.
      </Text>

      <Button
        label="Continuar"
        size={BUTTON_SIZES.LARGE}
        content={BUTTON_CONTENTS.ICON_TEXT}
        buttonStyle={BUTTON_STYLES.SECONDARY}
        style={styles.continueButton}
        onPress={onContinue}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  eyebrow: {
    ...fontVariants.montserrat.semiBold,
    color: colors.text.onBrandFaint,
    fontSize: 11,
    letterSpacing: 11 * 0.12,
  },
  title: {
    ...typography.h1,
    ...fontVariants.montserrat.bold,
    color: colors.text.onBrand,
    marginVertical: 14,
  },
  description: {
    ...typography.h6,
    ...fontVariants.montserrat.regular,
    lineHeight: 24,
    color: colors.text.onBrandFaint,
  },
  continueButton: {
    marginTop: 28,
    // Distância até o fim da tela no frame AUTH 01.
    marginBottom: 138,
    shadowColor: "#0A0538",
    shadowOffset: { width: 0, height: 12 },
    shadowOpacity: 0.28,
    shadowRadius: 24,
    elevation: 8,
  },
});
